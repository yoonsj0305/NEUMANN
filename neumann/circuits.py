"""Learn executable supports from tables and integrated trajectories.

Only the first two blocks select a program and fit its coefficients.
Subsequent independent blocks determine confidence and memory admission.
"""
from functools import lru_cache
from itertools import combinations, combinations_with_replacement, permutations
import numpy as np
from sense import Terms, read

@lru_cache(4)
def alphabet(d):
    x = [f'x{i}' for i in range(d)]
    names = ['1.0'] + x
    for k in (2, 3):
        names.extend(' '.join(p)+' *'*(k-1) for p in combinations_with_replacement(x,k))
    names.extend(t+' '+op for op in ('sin','cos','tanh') for t in x)
    return tuple(names), Terms([read(e)[0][0] for e in names]).g().astype(float)

def integrals(t,x,a):
    if len(t)<24 or not np.all(np.diff(t)>0):
        raise ValueError('short or unordered trajectory')
    h=max(2,len(t)//16)
    v=np.vstack((np.zeros(a.shape[1]),np.cumsum((a[1:]+a[:-1])*(np.diff(t)/2)[:,None],0)))
    def diff(z):
        q=np.cumsum(z,axis=0)
        q=(q[h:]-q[:-h])/h
        return q[2*h:]-q[:-2*h]
    return diff(v),diff(x)

def block(pair,flow=True):
    if flow:
        t,x=map(np.asarray,pair)
        if np.any(np.diff(t)<=0):
            starts=np.flatnonzero(np.diff(t)<=0)+1
            if np.any(t[starts]!=t[0]): raise ValueError('ambiguous time reset')
            groups=[block((t[ix],x[ix])) for ix in np.split(np.arange(len(t)),starts)]
            return tuple(map(np.vstack,zip(*groups)))
    else:
        x,y=map(np.asarray,pair)
    cols=list(x.T)
    pairs={(i,j):u*v for i,u in enumerate(cols) for j,v in enumerate(cols) if i<=j}
    products=[uv*cols[k] for (_,j),uv in pairs.items() for k in range(j,len(cols))]
    a=np.column_stack([np.ones(len(x)),x,*pairs.values(),*products,np.sin(x),np.cos(x),np.tanh(x)])
    return integrals(t,x,a) if flow else (a,y.reshape(len(x),-1))

def formula(names,ids,c):
    parts=[f'{names[i]} {float(v)!r} *' for i,v in zip(ids,c)]
    # Bound postfix stack even for dense external baselines.
    return ' '.join(part+(' +' if j else '') for j,part in enumerate(parts)) or '0.0'

def relative(a,b):
    r=float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-14))
    return r if np.isfinite(r) else float('inf')

@lru_cache(4)
def renamings(d):
    names,_=alphabet(d)
    idx={e:i for i,e in enumerate(names)}
    def swap(e,p):
        seq=[f'x{p[int(w[1:])]}' if w.startswith('x') else w for w in e.split()]
        if seq[-1]=='*': seq=sorted(w for w in seq if w!='*')+['*']*seq.count('*')
        return idx[' '.join(seq)]
    return tuple(tuple(swap(e,p) for e in names) for p in permutations(range(d)))

def signature(a,z,d):
    G=a[:,:1+d+d*(d+1)//2]
    beta=np.linalg.solve(G.T@G+.001*np.eye(G.shape[1]),G.T@z)
    return tuple(np.flatnonzero(abs(beta)>.14*np.max(abs(beta))).tolist())

def teach(index,tag,ids,d,frm,depth,origins,dirty=None):
    seen=set()
    for p in renamings(d):
        key=str(d)+':'+','.join(map(str,sorted(p[k] for k in tag)))
        code=','.join(map(str,sorted(p[k] for k in ids)))
        if (key,code) in seen: continue
        seen.add((key,code))
        if dirty is not None: dirty[key]=None
        node=index.setdefault(key,{})
        entry=node.setdefault(code,dict(count=0,origin=frm,depth=depth,parents=origins,sources=[]))
        if len(entry['sources'])<2 and frm not in entry['sources']: entry['sources'].append(frm)
        entry['count']+=1
        node['active']=sorted((k for k in node if k not in ('active','links')),
                              key=lambda k:(-node[k]['count'],len(k)))[:3]

def projected(a,z,batch,tol):
    gram=a.T@a
    rhs=a.T@z
    best=None
    for ids in batch:
        sub=gram[ids[:,:,None],ids[:,None,:]]
        y=rhs[ids]
        c=np.linalg.solve(sub+1e-10*np.eye(ids.shape[1]),y[...,None])[...,0]
        losses=1.-np.sum(y*c,axis=1)+(tol*.32)**2*ids.shape[1]
        k=int(losses.argmin())
        if best is None or losses[k]<best[0]: best=losses[k],tuple(map(int,ids[k]))
    return best[1]

def merge_term(a,z,rest):
    Q=np.linalg.qr(a[:,rest],mode='reduced')[0]
    candidates=a-Q@(Q.T@a)
    gain=np.abs(candidates.T@z)/(np.linalg.norm(candidates,axis=0)+1e-10)
    return int(gain.argmax())

class Circuits:
    def __init__(self,store,net=True):
        self.store=store
        self.net=net
        self.mem=store.facts.get('circuits10',{})
        self.queue=[]
        self.roles=self.mem.get('roles',{})
        rng=np.random.default_rng(10)
        base=store.facts.get('sense',{}).get('P',{})
        self.E=np.asarray(self.mem.get('E',base.get('E',rng.normal(0,.12,(256,12)))),float).copy()
        self.W=np.asarray(self.mem.get('W',rng.normal(0,.18,(18,12))))
        self.v=np.asarray(self.mem.get('v',np.zeros(12)))
        self.unpack()

    def unpack(self):
        self.compiled={d:[np.asarray(v,int) for v in vs] for d,vs in self.mem.get('compiled',{}).items()}
        self.witness={}
        self.dirty=dict.fromkeys(self.roles)
        self.evidence={}
        self.ready={}
        self.order={k:i for i,k in enumerate(self.roles)}
        self.first={}
        for key,node in self.roles.items():
            for code,entry in node.items():
                if code not in ('links','active'):
                    k=(key.split(':')[0],code)
                    self.witness.setdefault(k,entry['origin'])
                    self.first.setdefault(k,self.order[key])

    def rest(self):
        # Membership is monotonic. Only a changed signature can add evidence.
        changed=set()
        for key in self.dirty:
            bucket=self.roles[key]
            self.order.setdefault(key,len(self.order))
            d=key.split(':')[0]

            active=bucket.get('active',[])
            links={}
            for left,right in combinations(active,2):
                ids=set(left.split(','))&set(right.split(','))
                code=','.join(sorted(ids,key=int))
                if code and code not in bucket and bucket[left]['origin']!=bucket[right]['origin']:
                    links[code]=[left,right]
            bucket['links']=dict(sorted(links.items(),key=lambda p:-len(p[0].split(',')))[:2])
            for code,entry in bucket.items():
                if code not in ('active','links'):
                    k=(d,code)
                    if self.order[key]<self.first.get(k,float('inf')):
                        self.first[k]=self.order[key]
                        self.witness[k]=entry['origin']
                    sources=self.evidence.setdefault(k,set())
                    if len(sources)<2:
                        sources.update(entry['sources'])
                        if len(sources)>=2:
                            self.ready.setdefault(d,set()).add(code)
            changed.add(d)
        self.dirty.clear()
        compiled=self.mem.setdefault('compiled',{})
        for d in changed:
            group=self.ready.get(d,())
            if 0<len(group)<=32:
                ready=[list(map(int,k.split(','))) for k in group]
                batches=[sorted(r for r in ready if len(r)==size) for size in sorted({len(r) for r in ready})]
                compiled[d]=batches
                self.compiled[d]=[np.asarray(v,int) for v in batches]
            else:
                compiled.pop(d,None)
                self.compiled.pop(d,None)
        if not self.net or not self.queue: return
        g,x,y=map(np.concatenate,zip(*self.queue))
        self.queue.clear()
        for _ in range(14):
            e=np.tanh(g@self.E)
            a=np.column_stack((e,x))
            h=np.tanh(a@self.W)
            err=(1/(1+np.exp(-np.clip(h@self.v,-40,40)))-y)*(1+3*y)/len(y)
            delta=err[:,None]*self.v*(1-h*h)
            self.E-=.4*g.T@((delta@self.W[:12].T)*(1-e*e))
            self.W-=.8*a.T@delta
            self.v-=.8*h.T@err
        self.mem.update(E=self.E.tolist(),W=self.W.tolist(),v=self.v.tolist())
        self.store.facts['circuits10']=self.mem

    def solve(self,blocks,d,frm,keep,tol,refine=False):
        names,g=alphabet(d)
        a,y=map(np.vstack,zip(*blocks[:2]))
        scales=np.linalg.norm(a,axis=0)+1e-14
        a=a/scales
        out=[]
        for j,b in enumerate(y.T):
            scale=np.linalg.norm(b)+1e-14
            z=b/scale
            corr=np.abs(a.T@z)
            tag=signature(a,z,d) if keep or self.roles else ()
            pool=self.roles.get(str(d)+':'+','.join(map(str,tag)),{})
            calls=0
            def fit(ids,source):
                nonlocal calls
                calls+=1
                m=a[:,ids]
                c,_,rank,_=np.linalg.lstsq(m,z,rcond=1e-8)
                err=np.linalg.norm(z-m@c)
                return err**2+len(ids)*(tol*.32)**2,tuple(ids),c,source,rank==len(ids)
            choices=[]
            for code in dict.fromkeys([*pool.get('active',[]),*pool.get('links',{})]):
                choices.append(fit(tuple(map(int,code.split(','))),code))
            fast=bool(choices and min(q[0] for q in choices)<tol**2*.75)
            batch=self.compiled.get(str(d),())
            expanded=0
            if not fast and batch:
                q=fit(projected(a,z,batch,tol),'orbit')
                expanded=sum(len(v) for v in batch)
                if q[-1]:
                    choices.append(q)
                    fast=q[0]<tol**2*.75
            x=None
            if self.net and not fast and (keep or 'W' in self.mem):
                full=np.linalg.lstsq(a,z,rcond=1e-5)[0]
                x=np.column_stack((np.ones(len(names)),corr,corr**4,np.minimum(abs(full),1),
                                   np.log1p(100*abs(full)),np.arange(len(names))==j+1))
            if not fast and self.net and 'W' in self.mem:
                logits=np.tanh(np.column_stack((np.tanh(g@self.E),x))@self.W)@self.v
                ids=tuple(np.flatnonzero(logits>0).tolist())
                if 0<len(ids)<=8:
                    choices.append(fit(ids,'neural'))
                    fast=choices[-1][0]<tol**2*.75
            if not fast:
                # Schur downdates follow the marginal loss of removing a term.
                ids=list(range(len(names)))
                inv=np.linalg.inv(a.T@a+1e-9*np.eye(len(ids)))
                rhs=a.T@z
                while ids:
                    beta=inv@rhs[ids]
                    if len(ids)<=8: choices.append(fit(ids,'search'))
                    k=int(np.argmin(beta**2/np.maximum(inv.diagonal(),1e-12)))
                    ids.pop(k)
                    mask=np.arange(len(inv))!=k
                    col=inv[mask,k]
                    inv=inv[mask][:,mask]-np.outer(col,col)/inv[k,k]
            score,ids,c,src,rank=min(choices,key=lambda q:q[0])
            if rank and len(ids)>=2 and np.linalg.norm(c)>1.6:
                contrib=a[:,ids]*c
                inner=contrib.T@contrib
                np.fill_diagonal(inner,0)
                left,right=np.unravel_index(inner.argmin(),inner.shape)
                if inner[left,right]<-.2:
                    rest=[v for h,v in enumerate(ids) if h not in (left,right)]
                    replacement=merge_term(a,z,rest)
                    if replacement not in rest:
                        q=fit(sorted(rest+[replacement]),'exchange')
                        if q[0]<score and q[-1]: score,ids,c,src,rank=q
            # A simpler explanation must improve the fitting criterion and
            # strictly reduce arity. Held-out evidence never selects a rival.
            while (keep or (refine and not fast)) and rank and 2<=len(ids)<=8:
                rivals=[]
                for k in range(len(ids)):
                    if abs(c[k])<tol or np.linalg.norm(c)>1.6:
                        rivals.append(fit(ids[:k]+ids[k+1:],'reduced'))
                for left,right in combinations(ids,2):
                    if abs(a[:,left]@a[:,right])<.75: continue
                    rest=[v for v in ids if v not in (left,right)]
                    replacement=merge_term(a,z,rest)
                    if replacement not in rest:
                        rivals.append(fit(sorted(rest+[replacement]),'fusion'))
                best=min((q for q in rivals if q[-1]),key=lambda q:q[0],default=None)
                if not best or best[0]>=score: break
                score,ids,c,src,rank=best
            coef=c*scale/scales[list(ids)]
            err=max(relative(u[:,ids]@coef,v[:,j]) for u,v in blocks[2:])
            ok=bool(rank and err<tol and score<2*tol**2 and np.linalg.norm(c)<20 and scale>1e-10)
            parent=pool.get(src,{}).get('origin')
            if src=='orbit': parent=self.witness.get((str(d),','.join(map(str,ids))))
            parents=pool.get('links',{}).get(src,[]) if src not in pool else []
            depth=1+max((pool[t].get('depth',1) for t in parents),default=0)
            origins=[pool[t]['origin'] for t in parents]
            if keep and ok:
                teach(self.roles,tag,ids,d,frm,depth,origins,self.dirty)
                self.mem['roles']=self.roles
                self.store.facts['circuits10']=self.mem
                if x is not None: self.queue.append((g,x,np.isin(np.arange(len(names)),ids).astype(float)))
            out.append(dict(e=formula(names,ids,coef),law=ok,miss=err,source=src,
                            parent=parent,expanded=expanded,origins=origins,depth=depth,fits=calls,fast=bool(fast)))
        return out

def forecast_error(equations,records):
    from core import value
    if len(records)<2 or not all(equations) or len({np.asarray(x,float).tobytes() for t,x in records})<2: return float('inf')
    worst=0.
    for t,x in records:
        f=np.column_stack([value(x,e) for e in equations])
        if f.shape!=x.shape or not np.isfinite(f).all(): return float('inf')
        a,y=integrals(t,x,f)
        worst=max(worst,max(relative(a[:,i],b) for i,b in enumerate(y.T)))
    return worst
