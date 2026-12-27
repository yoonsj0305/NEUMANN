"""Does the whole pipeline run to the end? Two throwaway worlds that belong to no study (40 learning + 20 further + 20 evaluation problems), at most 3 unanswered problems x 5 candidates.
Prints only that each part finished and that the ledger adds up; no effect is read. python3 fe_smoke.py <empty dir>"""
import sys,json,os
import fe_world as W, fe_run as F, fe_score as C
d=sys.argv[1]; ws=['Z1','Z2']; C.OTHER.update({'Z1':'Z2','Z2':'Z1'}); C.H,C.LW=['Z1'],['Z2']
for w in ws:
    H,lv,P,V,T=W.layered(f'FAILEV-SMOKE|{w}',60,20); json.dump({'learn':P[:40],'more':P[40:],'eval':V},open(f'{d}/{w}_fit.json','w')); json.dump({'hidden':H,'layer':lv,'problems':T},open(f'{d}/{w}_truth.json','w')); F.start(d,w)
    s=F.rd(f'{d}/{w}_start.json'); s['unanswered']=s['unanswered'][:3]; F.wr(f'{d}/{w}_start.json',s)
for w in ws:
    for src in ws: F.resolve(d,w,src,(3,5))
    F.more(d,w,2); F.long(d,w); F.deep(d,w)
    for a in ('S','F','X','Splus','Flist','Long'): F.use(d,w,a)
r=C.final(d,ws); t=r['total computation']; a=r['arms']['F']; x=sum(v['learning s']+v['generation s']+v['formation cpu']+v['use s'] for v in a.values())
print('parts finished',sorted(os.listdir(d)).__len__(),'files; arms scored',sorted(r['arms']),'; ledger adds up',abs(x-t['F total s'])<1e-6,'; answers present',t['answer'] in ('yes','no','undecided'))
