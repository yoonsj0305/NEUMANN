"""Recount of PROTO1 from the raw files; shares no code with the prototype, the engine or judge.py. Written before any result was read. python3 recount.py <run dir>
It also recomputes the truth: the judged terms from the hidden law itself, with its own exact integer evaluator."""
import json,sys,random,collections
d=sys.argv[1]; W=range(1,11); J=lambda f:json.load(open(f)); CAP=10**15
def ev(t,e):
    if isinstance(t,str): return e[t]
    a=[ev(c,e) for c in t[1:]]
    if None in a: return None
    x,y=a[0],a[-1]; o=t[0]
    if o in('div','mod') and y==0: return None
    r=dict(inc=x+1,dec=max(0,x-1),dbl=2*x,half=x//2,sq=x*x,add=x+y,sub=max(0,x-y),mul=x*y,max=max(x,y),min=min(x,y)).get(o)
    if r is None: r=x//y if o=='div' else x%y
    return None if r>CAP else r
bad=0; S=collections.OrderedDict(); cost=collections.defaultdict(float); st=0
for i in W:
    F={o['id']:o for o in J(f'{d}/fit/T{i}_fit.json')['eval']}; T=J(f'{d}/truth/T{i}_truth.json')['problems']; want={}
    for k,o in F.items():
        f=list(o['fit']); q=T[k]; s=q['summed']; y=[b-a for a,b in zip(f,f[1:])] if s else f[:]; off=o['offset']+s; out=[]
        for _ in range(14): n=len(y); v=ev(q['term'],{'x':off+n,'r1':y[-1],'r2':y[-2],'r3':y[-3]}); y.append(v); out.append(out[-1]+v if s and out else f[-1]+v if s else v)
        want[k]=out; bad+=out!=q['judged']
    R=J(f'{d}/out/T{i}.json'); st+=R['start cpu']; A=dict(R['arms'],pure=J(f'{d}/pure/T{i}.json')['arms']['pure'])
    for a,x in A.items():
        assert {r['id'] for r in x['eval']}==set(want) and len(x['eval'])==120; S.setdefault(a,[]).append((sum(r['p']==want[r['id']] for r in x['eval']),sum(r['p'] is not None and r['p']!=want[r['id']] for r in x['eval']))); cost[a,'use']+=x['eval cpu']; cost[a,'more']+=x.get('grow cpu',0)+x.get('tune cpu',0)
print('judged terms that differ from the hidden law:',bad)
for a,v in S.items(): t=cost[a,'use']+cost[a,'more']+(400.27 if a=='pure' else st+(40 if ':net:' in a or ':tuned:' in a else 0)); print(f"{a:18s} right {sum(x for x,_ in v)} wrong {sum(y for _,y in v)} use {cost[a,'use']:.0f} total {t:.0f}")
def cmp(a,b):
    v=[(x[0]-y[0])/1.2 for x,y in zip(S[a],S[b])]; q=random.Random(a+b); m=sorted(sum(v[q.randrange(10)] for _ in v)/10 for _ in range(20000)); print(a,'-',b,'mean',round(sum(v)/10,2),'interval',round(m[500],2),round(m[19499],2),'up',sum(x>0 for x in v),[round(x,1) for x in v])
N='grown:tuned:100'
for b in S:
    if b!=N: cmp(N,b)
cmp('grown:net:100','own:net:100'); cmp('grown:none:100','own:engine:1')
