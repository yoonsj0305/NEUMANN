"""Why is a hidden concept not kept? For every hidden concept that the learner did not keep:
 seen   in how many of the learner's own solutions it occurs (by values)
 dJ     change of the rule's own objective (bits over the learner's own solutions + library) if the concept is added to what was learned; < 0 = the rule itself would want it
 gain   change in solved evaluation problems (20 s) if the concept is added to what was learned
python3 value.py <src> <group> <out>"""
import sys,json,time
SRC,G,OUT=sys.argv[1:4]; sys.argv=['x']
exec(open('/home/claude/abs2/more320.py').read().split('def main(')[0])
import numpy as np
n_l=80 if SRC=='H' else 320; H,P,V,T=layered(f'ABSVAL-DEV|H{G}' if SRC=='H' else f'ABSVAL-DEV-320|H{G}','H',n_l,120); lv=[1,1,1,2,2,2,3,3]
sn,row=stream(P,L.form,(10,20,40,80) if SRC=='H' else (20,40,80,160,320)); lang=sn[n_l]['lang']; S=[s for s in sn[n_l]['sols'] if L.ops(s.t)>0]; key=lambda b:L.PROBE.raw(b); known={key(c['body']) for c in lang.c}
def J(Cs):
    cb,wb=L.step_bits(Cs); tot=0
    def bsol(c):
        ok=~np.isnan(L.value(c['body'],L.PROBE.e)); return L.Solution(c['body'],{k:v[ok] for k,v in L.PROBE.e.items()},('#0','#1')+L.LEAVES)
    for c in Cs:
        s=bsol(c); e=[x for d in Cs if L.ops(d['body'])<L.ops(c['body']) for x in s.edges(d)]; tot+=cb*(s.size(e) if e else L.ops(c['body']))
    for s in S:
        e=[x for c in Cs for x in s.edges(c)]; z=s.size(e) if e else L.ops(s.t); tot+=(z-1)*cb+wb if z else 0
    return tot
def panel(lg):
    k=0; w=0
    for o in V:
        E.MEMO.clear(); r,_=E.attempt(o,lg,1.0); k+=r['p']==T[o['id']]['judged']; w+=r['p'] is not None and r['p']!=T[o['id']]['judged']
    return k,w
base=[{'arity':c['arity'],'body':c['body']} for c in lang.c]; j0=J(base); p0,w0=panel(lang); out=[]
for i,h in enumerate(H):
    seen=sum(bool(s.edges(h)) for s in S); r={'layer':lv[i],'ops':L.ops(h['body']),'arity':h['arity'],'seen':seen,'kept':key(h['body']) in known}
    ok=~np.isnan(L.value(h['body'],L.PROBE.e)); s=L.Solution(h['body'],{k:v[ok] for k,v in L.PROBE.e.items()},('#0','#1')+L.LEAVES); e=[x for c in base for x in s.edges(c)]; r['ops in learned language']=s.size(e) if e else L.ops(h['body'])
    if not r['kept']:
        r['dJ']=round(J(base+[h])-j0,1); k,w=panel(L.Lang(base+[h])); r['gain']=k-p0; r['wrong']=w-w0
    out.append(r)
allk,allw=panel(L.Lang(base+[h for h in H if key(h['body']) not in known])); ork,_=panel(L.Lang(H))
json.dump({'src':SRC,'group':G,'J':j0,'J hidden only':J([dict(h) for h in H]),'solved learned':p0,'learned+all missing':allk,'hidden only':ork,'concepts':out,'learned':[(c['arity'],c['body']) for c in lang.c],'learned seen':[sum(bool(s.edges(c)) for s in S) for c in base]},open(OUT,'w')); print(SRC,G,'done',flush=True)
