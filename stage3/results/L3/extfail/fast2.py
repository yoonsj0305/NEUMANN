import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from paths import *
from fast import *
from multiprocessing import Pool
B=L3; f=json.load(open(B+'sep/sep_fit.json')); t=json.load(open(B+'sep/sep_truth.json')); J={}
for s in f:
    Z={o['id']:o['judged'] for o in t[s]}
    for o in f[s]: J[o['id']]=(o['fit'],o['offset'],Z[o['id']],s)
U0=[(1,),(0,1),(0,0,1)]
ARMS={'learned':(LEARNED,2),'unlearned: lags, 2 steps':(U0,2),'unlearned: lags, 4 steps':(U0,4),'unlearned <=1 operation':(UN1,2),'unlearned <=2 operations':(UN2,2),"today's, 4 steps":([(1,)],4),'learned, one step':(LEARNED,1)}
def one(name):
    T,k=ARMS[name]; r={}
    for a,(v,off,z,s) in J.items():
        p,n,u=attempt(v,off,T,100,k); r[a]=(None if p is None else p==z,n,u)
    return name,r
if __name__=='__main__':
    with Pool(2) as p:
        out={}
        for n,r in p.imap_unordered(one,list(ARMS)): out[n]=r; print(n,flush=True)
    json.dump(out,open('fast2.json','w'))
