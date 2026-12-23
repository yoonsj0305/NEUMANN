"""Layered worlds: which intervention removes each failure. Frozen ABS programs; development worlds already used.
python3 layer.py <src H|L> <group> <out>"""
import sys,os,json,time
SRC,G,OUT=sys.argv[1:4]; sys.argv=['x']
code=open('/home/claude/abs2/more320.py').read().split('def main(')[0]; exec(code)
import abs_world as W
KEEP={}; real=W.problem
def rec(r,H): p=real(r,H); KEEP.setdefault(tuple(p['v'][:16]),[]).append(p); return p
W.problem=rec
n_l=80 if SRC=='H' else 320; H,P,V,T=layered(f'ABSVAL-DEV|H{G}' if SRC=='H' else f'ABSVAL-DEV-320|H{G}','H',n_l,120)
lv=[1,1,1,2,2,2,3,3]; info=lambda o:next(p for p in KEEP[tuple(o['fit'])] if 'layer' in p); key=lambda b:L.PROBE.raw(b)
sn,row=stream(P,L.form,(10,20,40,80) if SRC=='H' else (20,40,80,160,320)); lang=sn[n_l]['lang']; known={key(c['body']) for c in lang.c}
def go(o,lg,f=1.0):
    E.MEMO.clear(); r,s=E.attempt(o,lg,f); return ('U' if r['p'] is None else 'V' if r['p']==T[o['id']]['judged'] else 'W'),r.get('unk'),r['a'],s
c0=time.process_time(); out=[]
for o in V:
    p=info(o); use=sorted(set(p['uses'])); v,_,a,_=go(o,lang); v0,_,_,_=go(o,L.Lang())
    e={'id':o['id'],'layer':p['layer'],'k':p['k'],'shortest':p['shortest'],'abs':v,'reset':v0,'has':[key(H[i]['body']) in known for i in use],'use':use}
    # expressible: the hidden term itself, checked with nsub's semantics on all 30 values
    s=p['v']; y=[s[0]]+[b-c for c,b in zip(s,s[1:])] if p['summed'] else s
    e['expressible']=all(E.ev(p['term'],{'x':o['offset']+n,'r1':y[n-1],'r2':y[n-2],'r3':y[n-3]})==y[n] for n in range(4 if p['summed'] else 3,30))
    if v!='V':
        own=L.Lang([H[i] for i in use]); e['own concepts only']=go(o,own)[0]
        e['learned + missing']=go(o,L.Lang([{'arity':c['arity'],'body':c['body']} for c in lang.c]+[H[i] for i in use if key(H[i]['body']) not in known]))[0]
        e['x4']=go(o,lang,4.0)[:2]; e['x16']=go(o,lang,16.0)[:2]; e['none x16']=go(o,L.Lang(),16.0)[:2]
        if v=='W':                                    # is the observation the reason: the same search shown all 30 values
            full=dict(o,fit=s[:30]); e['30 shown']=go(full,lang)[0]
    out.append(e)
# funnel of every hidden concept over the learning stream
sols=sn[n_l]['sols']; byobs={}
ids=[o['id'] for o in P]; res=[(r['p'] is not None,r['p']==T[r['id']]['judged']) for r in row]
fun=[]
import numpy as np
solved=[i for i,(a,_) in enumerate(res) if a]                                                 # solutions in stream order
for i,h in enumerate(H):
    ex=[j for j,o in enumerate(P) if i in info(o)['uses']]; hit=[j for j in ex if res[j][1]]
    vis=[j for q,j in enumerate(solved) if sols[q].edges(h)]; 
    fun.append({'layer':lv[i],'arity':h['arity'],'ops':L.ops(h['body']),'exposed':len(ex),'solved':len(hit),'visible':len(set(vis)),'visible in exposed':len(set(vis)&set(ex)),'kept':key(h['body']) in known})
json.dump({'src':SRC,'group':G,'rows':out,'funnel':fun,'learned':len(lang.c),'learn_solved':sum(b for _,b in res),'cpu':round(time.process_time()-c0,1)},open(OUT,'w')); print(SRC,G,round(time.process_time()-c0,1),flush=True)
