"""development: evidence for the hidden concepts the engine lacks, against 300 random concepts of the same shapes; is the limit writing or recognising?"""
import sys; sys.path.insert(0,'/home/claude/neumann/stage3/neural')
from loop import *; import random
d='/home/claude/failev/w'; net=Net(sys.argv[1]); set_lib([]); bg,_=make(995,1500,3,7,0,7); tot=[]
import abs_world as AW
r=random.Random(3); null=[]
while len(null)<300:
    c=AW.concept(r)
    if c['arity']<=2 and len(totoks(c['body'],{}))<=7: null.append(c['body'])
Tn=[totoks(b,{}) for b in null]; prn=np.exp(codelen(net.p,bg,Tn,7)).mean(0)
for w in ('H1','H2','H3','H4','H5'):
    T=json.load(open(f'{d}/{w}_truth.json')); B,C,P,U,V,st=start(d,w); kn={raw(c['body']) for c in B}; own=[];R=[]
    for i,o in enumerate(P):
        for q in rows_of(o): own.append(i); R.append(q)
    R=np.array(R); own=np.array(own); H=[(l,F.tt(h['body'])) for h,l in zip(T['hidden'],T['layer'])]; H=[(l,b,raw(b) in kn) for l,b in H if len(totoks(b,{}))<=7]
    def sc(Tk,pr):
        lp=np.exp(codelen(net.p,R,Tk,7)); q=np.zeros((80,len(Tk)))
        for a,i in zip(lp,own): q[i]=np.maximum(q[i],a)
        return np.log1p(q/(10*pr+1e-7)).sum(0)
    Th=[totoks(b,{}) for _,b,_ in H]; s=sc(Th,np.exp(codelen(net.p,bg,Th,7)).mean(0)); n=np.sort(sc(Tn,prn)); print(w,[(l,'known' if k else 'lacking',L.ops(b),f'above {100*np.mean(n<x):.0f}%') for (l,b,k),x in zip(H,s)],flush=True); tot+=[np.mean(n<x) for (l,b,k),x in zip(H,s) if not k]
print('lacking: mean share of random concepts below',np.mean(tot),'above 95%:',sum(x>.95 for x in tot),'of',len(tot))
