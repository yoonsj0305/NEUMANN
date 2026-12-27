"""Is it the material or the criterion? The SAME rule `form`, unchanged, on different material (diagnosis; hidden terms are used, so this is no method):
 own            the learner's own solutions (as judged)
 true-solved    the hidden terms of exactly the problems it solved
 true-all       the hidden terms of all learning problems, solved or not
 true-unsolved  the hidden terms of the problems it did not solve
python3 material.py <src> <group> <out>"""
import sys,json
SRC,G,OUT=sys.argv[1:4]; sys.argv=['x']
exec(open('/home/claude/abs2/more320.py').read().split('def main(')[0])
import abs_world as W
KEEP={}; real=W.problem
def rec(r,H): p=real(r,H); KEEP.setdefault(tuple(p['v'][:16]),[]).append(p); return p
W.problem=rec
n_l=80 if SRC=='H' else 320; H,P,V,T=layered(f'ABSVAL-DEV|H{G}' if SRC=='H' else f'ABSVAL-DEV-320|H{G}','H',n_l,120)
info=lambda o:next(p for p in KEEP[tuple(o['fit'])] if 'layer' in p); key=lambda b:L.PROBE.raw(b); hid={key(h['body']) for h in H}
sn,row=stream(P,L.form,(10,20,40,80) if SRC=='H' else (20,40,80,160,320)); ok=[r['p']==T[r['id']]['judged'] for r in row]
def sol(o):
    p=info(o); s=p['v'][:16]; j=1 if p['summed'] else 0; y=[b-a for a,b in zip(s,s[1:])] if j else s; off=o['offset']+j; n=range(3,len(y))
    return L.Solution(p['term'],{'x':[off+i for i in n],'r1':[y[i-1] for i in n],'r2':[y[i-2] for i in n],'r3':[y[i-3] for i in n]})
def panel(lg):
    v=''
    for o in V:
        E.MEMO.clear(); r,_=E.attempt(o,lg,1.0); v+='U' if r['p'] is None else 'V' if r['p']==T[o['id']]['judged'] else 'W'
    return v
S=[sol(o) for o in P]; res={}
for n,m in (('none',[]),('own',None),('true-solved',[s for s,k in zip(S,ok) if k]),('true-unsolved',[s for s,k in zip(S,ok) if not k]),('true-all',S)):
    lg=sn[n_l]['lang'] if m is None else L.form(m) if m else L.Lang(); v=panel(lg); res[n]={'v':v,'solutions':len(m) if m is not None else sn[n_l]['n'],'concepts':len(lg.c),'hidden kept':sum(key(c['body']) in hid for c in lg.c)}; print(SRC,G,n,v.count('V'),v.count('W'),res[n]['concepts'],res[n]['hidden kept'],flush=True)
v=panel(L.Lang(H)); res['hidden']={'v':v,'concepts':8,'hidden kept':8,'solutions':0}
json.dump({'src':SRC,'group':G,'res':res,'layer':[info(o)['layer'] for o in V]},open(OUT,'w')); print(SRC,G,'hidden',v.count('V'),flush=True)
