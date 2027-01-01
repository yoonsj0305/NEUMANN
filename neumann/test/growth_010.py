"""Fit only on observations. Never pass evaluation seeds, formulas or scores to the solver."""
import sys,os,time,resource,json,random,itertools
from life import Neumann,spoken,others,lab_
import numpy as np
from core import value
from circuits import alphabet,block,formula,relative

def table(k,training=False,shift=False):
    g=np.random.default_rng(k)
    if training:
        i=k%3
        i,j,l=i,(i+1)%3,(i+2)%3
        a,c,d=g.uniform(.35,1.4,3)
    else:
        a,c,d=g.uniform(.25,1.6,3)
        i,j,l=g.permutation(3)
    def target(X):
        x,y,z=X[:,i],X[:,j],X[:,l]
        if shift: return a*x*y-c*z**3+d*(np.cos(y) if k%2 else np.tanh(x))
        return a*x-c*x*y+d*(np.sin(z) if k%2 else z**2)
    runs=[]
    for _ in range(4):
        X=g.uniform(-1,1,(36,3))
        y=target(X)
        runs.append((X,y+g.normal(0,.01*y.std(),len(y))))
    X=g.uniform(-1.6,1.6,(250,3))
    return str(k),3,runs,lambda E:relative(value(X,E[0]),target(X))

def flow(k,count,noise=.001):
    g=np.random.default_rng(k)
    a,c,d=g.uniform(.35,.8,(3,3)); p=g.permutation(3)
    def f(x):
        u=x[:,p];v=np.roll(u,1,axis=1);w=np.roll(u,2,axis=1)
        return -a*u+c*u*v+d*(np.sin(w) if k%2 else w*w)
    t=np.linspace(0,.65,400//count)
    x=g.uniform(-.8,.8,(count,3)); R=[x]
    for h in np.diff(t):
        v=f(x);w=f(x+h*v/2);y=f(x+h*w/2)
        x=x+h*(v+2*w+2*y+f(x+h*y))/6
        R.append(x)
    X=np.random.default_rng(k+119).uniform(-1,1,(256,3))
    true=f(X)
    def judge(E): return max(relative(value(X,e),true[:,j]) for j,e in enumerate(E))
    runs=[(t,z*(1+noise*g.normal(size=z.shape))) for z in np.stack(R,1)]
    return str(k),3,[tuple(map(np.concatenate,zip(*runs[i::4]))) for i in range(4)],judge

def ode(p):
    lab=lab_(p,.01)
    g=np.random.default_rng(42)
    u=p['U'][0];runs=[]
    for i in range(12):
        q=lab(u if i==0 else u*(1+g.normal(0,.3,len(u)))+.15*g.normal(size=len(u)))
        if q is not None: runs.append(q)
        if len(runs)==4: break
    return p['id'],len(u),runs,lambda E:others.right(p,E)

def external(runs,d,temporal,mode):
    B=[block(r,temporal) for r in runs]
    A,Y=map(np.vstack,zip(*B[:2]))
    names=alphabet(d)[0]
    E=[];law=True
    scales=np.linalg.norm(A,axis=0)+1e-14
    a=A/scales
    if mode=='oracle3':
        G=a.T@a
        idx=np.array(list(itertools.combinations(range(len(names)),3)))
        inv=np.linalg.inv(G[idx[:,:,None],idx[:,None,:]]+1e-10*np.eye(3))
    for j,y in enumerate(Y.T):
        if mode=='oracle3':
            rhs=(a.T@y)[idx]
            ids=idx[np.argmax(np.einsum('ij,ijk,ik->i',rhs,inv,rhs))]
            coef=np.zeros(len(names))
            coef[ids]=np.linalg.lstsq(a[:,ids],y,rcond=1e-8)[0]/scales[ids]
        else:
            from pysindy import STLSQ
            z=np.linalg.norm(y)+1e-14; choices=[]
            for t in (.003,.01,.03,.1,.2):
                c=STLSQ(threshold=t,alpha=1e-5).fit(a,y/z).coef_.ravel()*z/scales
                choices.append((relative(A@c,y)**2+(.025*.32)**2*np.count_nonzero(c),c))
            coef=min(choices,key=lambda q:q[0])[1]
            ids=np.flatnonzero(coef)
        E.append(formula(names,ids,coef[ids]))
        law &= max(relative(U@coef,V[:,j]) for U,V in B[2:])<.025
    return E,law,[]

def evaluate(model,items,mode,temporal,train=False):
    rows=[]
    for i,(key,d,runs,judge) in enumerate(items):
        start=time.process_time()
        try:
            if len(runs)<4: raise ValueError('missing records')
            if mode in ('sindy','oracle3'): E,ok,R=external(runs,d,temporal,mode)
            else:
                A=model.infer_blocks(runs,flow=temporal,frm=key,keep=train,net=mode!='nonet')
                E=spoken(A); R=[a.raw for a in A.values()]
                ok=all(a.law for a in A.values())
            if train and mode!='awake' and ((i+1)%8==0 or i+1==len(items)):
                model.consolidate()
            cpu=time.process_time()-start
            off=judge(E)
            if not np.isfinite(off): raise ValueError('nonfinite result')
            r=dict(e=E,law=bool(ok),off=off,r=R)
        except Exception as ex:
            cpu=time.process_time()-start
            r=dict(error=repr(ex),off=9.,law=False)
        rows.append(dict(id=key,cpu=cpu,**r))
    return rows

def launch(task,start):
    temporal=task not in ('new','repeat')
    if task=='ode':
        P=others.load('life'); Q=others.load('sealed')
        assert [p['id'] for p in P]==[r['id'] for r in json.load(open('run/w09/L_awake_life.json'))['L']]
        assert [p['id'] for p in Q]==[r['id'] for r in json.load(open('run/w09/sealed_L_sleep__20.json'))['R']]
        train=list(map(ode,P));test=list(map(ode,Q))
    else:
        train=[table(i,True) for i in range(96)]
        if temporal: test=[flow(k,4 if task=='flow4' else 16,.01 if task=='noise' else .001) for k in range(start,start+192)]
        else: test=[table(k,shift=task=='new') for k in range(start,start+384)]
    def emit(mode,n,hist,seed):
        R=evaluate(n,test,mode,temporal)
        print(json.dumps(dict(mode=mode,k=len(hist),seed=seed,train=hist,tc=sum(p['cpu'] for p in hist),
            cpu=sum(p['cpu'] for p in R),rows=R,rss=resource.getrusage(0).ru_maxrss,
            bytes=len(json.dumps(n.store.facts,default=float))),default=float,allow_nan=False),flush=True)
    for seed in range(5):
        items=train.copy()
        if seed: random.Random(seed).shuffle(items)
        emit('cold',Neumann('',0),[],seed)
        for mode in ('full','nonet','awake'):
            n=Neumann('',0); hist=[]
            for k in [8,32,64,len(items)]:
                hist+=evaluate(n,items[len(hist):k],mode,task=='ode',True)
                if k==len(items) or (mode=='full' and task in ('ode','repeat')): emit(mode,n,hist,seed)
    from pysindy import STLSQ
    emit('sindy',Neumann('',0),[],0)
    if task in ('flow16','noise'): emit('oracle3',Neumann('',0),[],0)
if __name__=='__main__': launch(sys.argv[1],int(sys.argv[2]))
