"""How many unsolved problems must give right evidence before the unchanged rule gains? True terms of k of the learner-visible unsolved problems, three nested draws. H1-H5, diagnosis only.
python3 dose.py <group> <out>"""
import sys,json,random
_g,OUTFILE=sys.argv[1:3]; sys.argv=['x',_g,'/dev/null']
code=open('ceiling.py').read().split("own,_,_=pool(S)")[0].replace("D[o['id']]['p']!=T[o['id']]['judged']","D[o['id']]['p'] is None"); exec(code)
import time
_o=OUTFILE
res={}; t0=time.process_time(); rt=[]
for o in P:
    if D[o['id']]['p'] is None: E.MEMO.clear(); t=time.process_time(); E.attempt(o,sn[80]['lang'],1.0); rt.append(time.process_time()-t)
for d in range(3):
    order=list(range(len(Q))); random.Random(f'dose|{G}|{d}').shuffle(order)
    for k in (4,8,12,16,len(Q)):
        if k==len(Q) and d: continue
        lg=L.form(S+[Q[i] for i in order[:k]]); v=panel(lg); res[f'{"all" if k==len(Q) else k}|{d}']=[v.count('V'),v.count('W'),len(lg.c)]
json.dump({'g':_g,'unsolved':len(Q),'base':panel(sn[80]['lang']).count('V'),'res':res,'cpu per unsolved attempt':sum(rt)/len(rt),'nominal per unsolved attempt':sum(D[o['id']]['a'] for o in P if D[o['id']]['p'] is None)*E.K/len(rt),'learn nominal':sn[80]['work']*E.K},open(_o,'w')); print(_g,len(Q),res,round(sum(rt)/len(rt),3),flush=True)
