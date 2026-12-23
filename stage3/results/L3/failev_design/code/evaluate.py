"""FAILEV: the evaluation problems with the frozen concept sets. Writes predictions only; no answers here.   python3 evaluate.py <P> <O> <w>"""
import sys,json,time
from common import *
PD,OD,W=sys.argv[1:4]; T0=time.process_time(); V=json.load(open(f'{PD}/{W}.json'))['eval']; F=json.load(open(f'{OD}/form_{W}.json')); done,out={},{}
for a,C in F['libs'].items():
    lg=lang(C)
    if lg.key not in done:
        rows=[]
        for o in V: E.MEMO.clear(); r,_=E.attempt(o,lg,1.0); rows.append([o['id'],r['p'],r['a']])
        done[lg.key]=rows
    out[a]=done[lg.key]
dump({'pred':out,'work run':sum(r[2] for R in done.values() for r in R),'cpu':time.process_time()-T0},f'{OD}/eval_{W}.json'); print('eval',W,'done',flush=True)
