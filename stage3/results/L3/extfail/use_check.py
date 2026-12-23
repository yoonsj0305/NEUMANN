"""Case (c) without circularity: the law comes from the witness (computed from the OEIS terms), not from an engine's answer.
For every external evaluation problem with a witness: does one of the group's learned concepts occur in it, and was the problem then solved?"""
import os,sys
from concepts import *
from paths import HERE,load
X=load('laws.json'); Wt=load('witness.json'); c=collections.Counter(); rows=[]
def tt(t): return t if isinstance(t,str) else tuple(tt(x) for x in t)
for g in [g for g in fit if g[0]=='E']:
    lang=L.Lang([tup(z) for z in json.load(open(RR+f'learn_{g}.json'))['ABS']['snapshots']['80']['concepts']]); ev={(e['arm'],e['n']):{r['id']:r for r in e['rows']} for e in json.load(open(RR+f'eval_{g}.json'))}
    for o in fit[g]['eval']:
        w=Wt.get(o['id']); 
        if not w or not w.get('best'): continue
        y=tr[g]['problems'][o['id']]['judged']; z,d,_,term=w['best']; r0,r1=ev['RESET',0][o['id']],ev['ABS',80][o['id']]
        t=ast.literal_eval(term) if isinstance(term,str) and term[0] in "('" else term; t=tt(t)
        if isinstance(t,str): c['no operation in the law']+=1; continue
        s=sol(o,d,t); e=[x for q in lang.c for x in s.edges(q)]; n0=s.size([]); n1=s.size(e) if e else n0
        k=(n1<n0,r0['p'][0]==y,r1['p'][0]==y); c['concept fits' if k[0] else 'no concept fits','RESET right' if k[1] else 'RESET not','ABS right' if k[2] else 'ABS not']+=1
        if k[0] and not k[2] or not k[1]: rows.append((o['id'],g,'size',n0,'with concepts',n1,'RESET',k[1],'ABS',k[2]))
for k,v in c.items(): print(k,v)
for r in rows: print(r)
