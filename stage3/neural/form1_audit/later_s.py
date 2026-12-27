"""D: the later problems with the law the symbolic baseline formed (sym.txt), through the execution session's own frozen loop (form1/later.py), 1 CPU second per problem; the silence rule on and off.
Transitions never seen while learning are left as 'stay'. python3 later_s.py"""
import sys,json,lzma; sys.path.insert(0,'../form1'); sys.dont_write_bytecode=True
import later as Z
from multiprocessing import Pool
P={p['id']:p for p in json.load(lzma.open('../form1/dev/dev_v2.json.xz'))}; S={l.split(' ',1)[0]:json.loads(l.split(' ',1)[1]) for l in open('sym.txt')}
def job(w):
    p=P[w]; s=S[w]; ps=[]
    if s['found']=='law': t=s['tab']; ps=[Z.Principle(range(8),[[q if q>=0 else i for q in r] for i,r in enumerate(t)],s['m'])]
    o=dict(right=0,wrong=0,silent=0,none=0,silent_right=0); ev0=Z.evidence
    for q in p['later']:
        Z.evidence=lambda v:1e9
        a,r,_,_=Z.answer(q['y'],ps,1.); ok=a==q['y'][16:30]; Z.evidence=ev0
        if a is None: o['none']+=1; continue
        # the rule of later.answer, applied to the same law
        import math
        lat=len(ps[0].starts(q['y'][:16])) if ps else 0; f=lambda pr:Z.nops(r[0])*3.585+Z.nleaf(r[0])*(math.log2(5) if pr else 2)+(math.log2(lat) if pr and lat>1 else 0)
        z=f(Z.uses(r[0])); sil=ev0(q['y'][:16])-z<-10; o['silent' if sil else 'right' if ok else 'wrong']+=1; o['silent_right']+=sil and ok
    return w,s['found'],o
if __name__=='__main__':
    T={}
    with Pool(2) as pool:
        for w,f,o in pool.imap(job,[w for w in P if P[w]['later']]):
            print(w,f,o,flush=True)
            for k,v in o.items(): T[k]=T.get(k,0)+v
    print('S over 160 later problems',T,'| right with the silence rule %.1f%%, without it %.1f%%'%(T['right']/1.6,(T['right']+T['silent_right'])/1.6))
