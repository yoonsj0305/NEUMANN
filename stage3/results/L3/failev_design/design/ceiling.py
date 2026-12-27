"""Upper bound for the contract, on H1-H5 only (diagnosis with hidden terms, no method; the treatment itself is not run).
Same rule, 2 x 2: where candidates come from (own solutions | own solutions + true terms of the unsolved problems) x what selects among them (own | own + true).
python3 ceiling.py <group> <out>"""
import sys,json
_g,_o=sys.argv[1:3]
from pool import *
G,OUT=_g,_o
import abs_world as W
KEEP={}; real=W.problem
def rec(r,H): p=real(r,H); KEEP.setdefault(tuple(p['v'][:16]),[]).append(p); return p
W.problem=rec
H,P,V,T=world('H',G); info=lambda o:next(p for p in KEEP[tuple(o['fit'])] if 'layer' in p); raw=lambda b:L.PROBE.raw(b); hid={raw(h['body']):i for i,h in enumerate(H)}
sn,row=stream(P,L.form); S=sn[80]['sols']; D={r['id']:r for r in row}
def sol(o):
    p=info(o); s=p['v'][:16]; j=1 if p['summed'] else 0; y=[b-a for a,b in zip(s,s[1:])] if j else s; off=o['offset']+j; n=range(3,len(y))
    return L.Solution(p['term'],{'x':[off+i for i in n],'r1':[y[i-1] for i in n],'r2':[y[i-2] for i in n],'r3':[y[i-3] for i in n]})
Q=[sol(o) for o in P if D[o['id']]['p']!=T[o['id']]['judged']]
def panel(lg):
    v=''
    for o in V:
        E.MEMO.clear(); r,_=E.attempt(o,lg,1.0); v+='U' if r['p'] is None else 'V' if r['p']==T[o['id']]['judged'] else 'W'
    return v
own,_,_=pool(S); wide,_,_=pool(S+Q); res={}
for n,(c,e) in {'pool own, evidence own':(own,S),'pool own, evidence own+true':(own,S+Q),'pool own, evidence true only':(own,Q),'pool wide, evidence own':(wide,S),'pool wide, evidence own+true':(wide,S+Q)}.items():
    lg=select(e,c); v=panel(lg); res[n]={'v':v,'concepts':len(lg.c),'hidden':sorted(hid[raw(q['body'])] for q in lg.c if raw(q['body']) in hid),'pool':len(c),'bodies':[(q['arity'],q['body']) for q in lg.c]}; print(G,n,v.count('V'),v.count('W'),'concepts',len(lg.c),'hidden',res[n]['hidden'],'pool',len(c),flush=True)
json.dump({'group':G,'unsolved':len(Q),'res':res,'layer':[info(o)['layer'] for o in V]},open(OUT,'w'))
