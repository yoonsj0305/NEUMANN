"""After the verdict, outside it: where the right re-solutions lose their value. Uses the raw files of the run only; the engine and the formation rule are not run again.
python3 posthoc.py <run dir>"""
import sys,json,os
S3=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,S3); import abs_lang as L
d=sys.argv[1]; H=['H1','H2','H3','H4','H5']; Lw=['L1','L2','L4','L5','L6']; W=H+Lw; J=lambda f:json.load(open(f)); tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t); raw=lambda b:L.PROBE.raw(tt(b))
def true(o,p):
    s=o['fit']; j=1 if p['summed'] else 0; y=[b-a for a,b in zip(s,s[1:])] if j else s; off=o['offset']+j; n=range(3,len(y)); return L.Solution(tt(p['term']),{'x':[off+i for i in n],'r1':[y[i-1] for i in n],'r2':[y[i-2] for i in n],'r3':[y[i-3] for i in n]})
def subs(t):
    if isinstance(t,str): return
    yield t
    for c in t[1:]: yield from subs(c)
def written(t,h):
    """does some part of the written term have exactly the shape of the concept body (same operation tree, holes stand for any part)?"""
    def m(p,q,b):
        if isinstance(p,str):
            if p[0]=='#':
                if p in b: return b[p]==q
                b[p]=q; return True
            return p==q
        return not isinstance(q,str) and p[0]==q[0] and len(p)==len(q) and all(m(x,y,b) for x,y in zip(p[1:],q[1:]))
    return any(m(h,u,{}) for u in subs(t))
tot={}
def add(k,v): tot[k]=tot.get(k,0)+v
for w in W:
    g='H' if w in H else 'L'; st=J(f'{d}/learn/{w}_start.json'); T=J(f'{d}/eval/{w}_truth.json'); P={o['id']:o for o in J(f'{d}/eval/{w}_fit.json')['learn']}; R=[json.loads(l) for l in open(f'{d}/learn/{w}_resolve_{w}.jsonl')]; pr=T['problems']; have={raw(c['body']) for c in st['library']}; lack=[tt(h['body']) for h in T['hidden'] if raw(h['body']) not in have]
    A=[r for r in R if r['best']]; un=[r for r in R if not r['best']]; right=[r for r in A if r['best']['p']==pr[r['id']]['judged']]; add(g+' failed',len(R)); add(g+' kept',len(A)); add(g+' right',len(right))
    ls=[L.Solution(tt(r['best']['solution']['term']),{k:tuple(v) for k,v in r['best']['solution']['obs'].items()}) for r in right]; lt=[true(P[r['id']],pr[r['id']]) for r in right]; lu=[true(P[r['id']],pr[r['id']]) for r in un]
    p1={raw(c['body']) for c in J(f'{d}/learn/{w}_use_F.json')['pool']}; p0={raw(c['body']) for c in st['pool']}; lb={raw(c['body']) for c in J(f'{d}/learn/{w}_use_F.json')['library']}; add(g+' listed before',sum(raw(h) in p0 for h in lack)); add(g+' listed with F',sum(raw(h) in p1 for h in lack)); add(g+' kept by F',sum(raw(h) in lb for h in lack))
    for s,t in zip(ls,lt): add(g+' ops: re-solution',L.ops(s.t)); add(g+' ops: true term',L.ops(t.t)); add(g+' true term contains a lacking concept (written)',any(written(t.t,h) for h in lack)); add(g+' re-solution contains a lacking concept (written)',any(written(s.t,h) for h in lack)); add(g+' re-solution contains a lacking concept (by value)',any(bool(s.edges({'arity':len({l for l in L.leaves(h) if l[0]=="#"}),'body':h})) for h in lack))
    for h in lack:
        add(g+' lacking',1); add(g+' lacking, written in >=2 true terms of the rightly re-solved',sum(written(t.t,h) for t in lt)>=2); add(g+' lacking, written in >=2 re-solutions',sum(written(s.t,h) for s in ls)>=2); add(g+' lacking, written in >=2 true terms of the never re-solved',sum(written(t.t,h) for t in lu)>=2)
    for a in ('F','X','Splus','Flist','Long'):
        f=f'{d}/learn/{w}_use_{a}.json'
        if not os.path.exists(f): continue
        x=J(f'{d}/learn/{w}_use_S.json')['eval']; y=J(f)['eval']; ok=lambda r:r['p']==pr[r['id']]['judged']; add(f'eval {a}: newly solved',sum(ok(q) and not ok(p) for p,q in zip(x,y))); add(f'eval {a}: lost',sum(ok(p) and not ok(q) for p,q in zip(x,y)))
    lay={}
    for r in A: lay[pr[r['id']]['layer']]=lay.get(pr[r['id']]['layer'],0)+1
    for l in (1,2,3): add(f'layer {l}: failed',sum(pr[r['id']]['layer']==l for r in R)); add(f'layer {l}: re-solved',lay.get(l,0))
for k,v in sorted(tot.items()): print(k,v)
c=lambda q:round(sum(q),1); print('cpu s: learning',c(J(f'{d}/learn/{w}_start.json')['cpu'] for w in W),'F trials',c(json.loads(l)['cpu'] for w in W for l in open(f'{d}/learn/{w}_resolve_{w}.jsonl')),'F formation',c(J(f'{d}/learn/{w}_use_F.json')['form_cpu'] for w in W),'F evaluation',c(r['cpu'] for w in W for r in J(f'{d}/learn/{w}_use_F.json')['eval']),'S evaluation',c(r['cpu'] for w in W for r in J(f'{d}/learn/{w}_use_S.json')['eval']),'S 16x evaluation',c(r['cpu'] for w in W for r in J(f'{d}/learn/{w}_deep.json')['16']),'wall h',round(sum(json.loads(l)['wall'] for l in open(f'{d}/log.jsonl'))/3600,2))
