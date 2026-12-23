"""The same classification, unchanged, on the 4,506 external problems of the separation test and the 640 of the long stream."""
from paths import *
import json,sys,os
from multiprocessing import Pool
from laws import entry,cfinite,precursive
import witness as W
B=L3
S,seen=None,None
def init():
    global S,seen; S,seen=W.levels()
def job(a):
    i,v,off=a; e=entry(i); c=cfinite(e['v']); p=None if c else precursive(e['v'],e['off']); L=W.linear(v,off) if v else []; best=None
    for d,x in L:
        b=(0,'zero') if not any(x) else W.smallest(x,S,seen,W.table(v,d),off+d)
        if b and (best is None or b[0]+d<best[0]+best[1]): best=(b[0],d,x,b[1])
    return i,{'N':e['N'],'K':e['K'],'cfin':[c[0],[str(x) for x in c[1]],c[2]] if c else None,'prec':p,'laws':L,'best':best}
if __name__=='__main__':
    f=json.load(open(B+'sep/sep_fit.json')); t=json.load(open(B+'sep/sep_truth.json')); J=[]
    for s in f:
        T={o['id']:o['judged'] for o in t[s]}
        for o in f[s]: J.append((o['id'],o['fit']+T[o['id']],o['offset']))
    for o in json.load(open(B+'abs/long_fit.json'))['LONG']['learn']:
        e=entry(o['id']); J.append((o['id'],e['v'][:30],o['offset']))
    with Pool(2,init) as p: R=dict(p.imap_unordered(job,J,chunksize=20))
    json.dump(R,open('sep_laws.json','w')); print(len(R))
