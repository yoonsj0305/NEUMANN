"""The integrated prototype v1 on one world. Learner side: shown terms only, no truth file is opened.
  python3 proto.py <dir> <world> <out> <net.pkl> <setting>...      setting = lib:net:W, lib in own|grown|stitch, net in net|tuned|none, W columns kept per level; own:engine:f is the frozen engine alone with f times its budget
own    the library the frozen engine formed from its own 80 learning problems
grown  the same frozen rule on those solutions plus the ones the weaver found for the learning problems the engine left (engine <- net)
stitch as grown, but the library is Stitch's (Bowers et al. 2023, stitch_core, setting of abs_config.json) on the same solutions: strong classical baseline
tuned  the net after TUNE CPU seconds of lessons built from the grown library (net <- engine)"""
from solve import *
TUNE=30.0; K=6; cap=lambda W:min(4000000,max(1000000,4000*W))
def sol_of(o,b):
    k,t=b[2],b[1]; c=list(o['fit'])
    for _ in range(k): c=[y-x for x,y in zip(c,c[1:])]
    off=o['offset']+k; n=range(3,len(c)); return L.Solution(t,{'x':[off+i for i in n],'r1':[c[i-1] for i in n],'r2':[c[i-2] for i in n],'r3':[c[i-3] for i in n]})
def grow(D,st,W,mode,rule='form'):
    """solutions the weaver adds for learning problems that the engine with its final library does not answer, and the library the frozen rule forms from all"""
    B=F.con(st['library']); lg=L.Lang(B); set_lib(lib_tokens(B)); S=[F.sol(p) for p in st['solutions']]; n=0; sols=[]
    have={r['id'] for r in st['rows'] if r['p'] is not None}
    for o in D['learn']:
        if o['id'] in have: continue
        r,s=F.attempt(o,lg)
        if s: S.append(L.Solution(*s)); continue
        b,_,_=weave_problem(o,B,W,K,cap(W),mode)
        if b: S.append(sol_of(o,b)); n+=1; sols.append((o['id'],b[0],b[1]))
    z=json.load(open(S3+'/abs_config.json'))['stitch']; lang=L.form(S) if rule=='form' else L.stitch(S,z['K'],z['order']); return F.con(lang.c),n,sols
def answer(o,B,lg,W,mode):
    r,_=F.attempt(o,lg)
    if r['p'] is not None: return r['p'],'engine'
    b,_,_=weave_problem(o,B,W,K,cap(W),mode); return (b[0],'weave') if b else (None,None)
if __name__=='__main__':
    d,w,out,nf=sys.argv[1:5]; st=F.rd(f'{d}/{w}_start.json'); D=F.rd(f'{d}/{w}_fit.json'); base=pickle.load(open(nf,'rb')); own=F.con(st['library']); R={'world':w,'start cpu':st['cpu'],'arms':{}}; G_={}
    for s in sys.argv[5:]:
        lib,net,W=s.split(':'); W=int(W)
        if net=='engine':
            c=time.process_time(); lg=L.Lang(own); A=[]
            for o in D['eval']: q=time.process_time(); A.append({'id':o['id'],'p':F.attempt(o,lg,float(W))[0]['p'],'by':'engine','cpu':round(time.process_time()-q,5)})
            R['arms'][s]={'eval cpu':time.process_time()-c,'library':own,'eval':A}; F.wr(f'{out}/{w}.json',R); continue
        mode=1 if net=='none' else 0; load(base['p']); c=time.process_time(); e={}
        if lib!='own':
            if (lib,mode,W) not in G_: x=grow(D,st,W,mode,'stitch' if lib=='stitch' else 'form'); G_[lib,mode,W]=x+(time.process_time()-c,)
            B,n,sols,gc=G_[lib,mode,W]; e.update({'grow cpu':gc,'woven for learning':n,'woven':sols})
        else: B=own
        set_lib(lib_tokens(B)); c=time.process_time()
        if net=='tuned': p,_,_,_=train([jnp.asarray(a) for a in base['p']],TUNE,77,lr=5e-4); load(p); e['tune cpu']=time.process_time()-c
        lg=L.Lang(B); c=time.process_time(); A=[]
        for o in D['eval']: q=time.process_time(); p,by=answer(o,B,lg,W,mode); A.append({'id':o['id'],'p':p,'by':by,'cpu':round(time.process_time()-q,5)})
        e.update({'eval cpu':time.process_time()-c,'library':B,'eval':A}); R['arms'][s]=e
    F.wr(f'{out}/{w}.json',R); print(w,'done',flush=True)
