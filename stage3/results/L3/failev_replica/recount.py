"""Recount of FAILEV from the raw files, sharing no code with the test program, its scorer or the engine. Written while the run was going on, before any effect was read.
  python3 recount.py <run dir>
1 replays every kept re-solution (own evaluator, exact integers): does it give the 16 shown terms, and are its next 14 the stored prediction?  2 recounts right answers, K1-K3, the ledger.
3 decides equality of concepts as functions with own random inputs (both orders of the holes)."""
import sys,json,random,itertools
d=sys.argv[1]; H=['H1','H2','H3','H4','H5']; Lw=['L1','L2','L4','L5','L6']; W=H+Lw; nxt=dict(zip(W,H[1:]+H[:1]+Lw[1:]+Lw[:1])); J=lambda f:json.load(open(f)); CAP=10**15
ksec=J(__file__.rsplit('/',1)[0]+'/../phaseB/ar58/calibration.json' if '/' in __file__ else '../phaseB/ar58/calibration.json')['k_cpu_per_application']
def ev(t,e):
    if isinstance(t,str): return e.get(t)
    a=[ev(c,e) for c in t[1:]]
    if None in a: return None
    o=t[0]; x=a[0]; y=a[1] if len(a)>1 else None
    if o in('div','mod') and y==0: return None
    v={'inc':lambda:x+1,'dec':lambda:x-1 if x>0 else 0,'dbl':lambda:x+x,'half':lambda:x>>1,'sq':lambda:x**2,'add':lambda:x+y,'sub':lambda:x-y if x>y else 0,'mul':lambda:x*y,'div':lambda:x//y,'mod':lambda:x%y,'max':lambda:x if x>y else y,'min':lambda:x if x<y else y}[o]()
    return None if v>CAP else v
def replay(term,fit,off):
    """does the term give the shown sequence, directly or as its differences? returns the next 14"""
    for diff in (0,1):
        y=[b-a for a,b in zip(fit,fit[1:])] if diff else list(fit); o=off+diff
        if min(y)<0: continue
        e=lambda i:{'x':o+i,'r1':y[i-1],'r2':y[i-2],'r3':y[i-3]}
        if all(ev(term,e(i))==y[i] for i in range(3,len(y))):
            out=[]; last=fit[-1]
            for _ in range(14):
                v=ev(term,e(len(y)))
                if v is None: out.append(None); break
                y.append(v); last=last+v if diff else v; out.append(last)
            return out
    return None
rnd=random.Random(20261223); PTS=[{k:rnd.choice((rnd.randint(0,12),rnd.randint(0,70),rnd.randint(0,1500))) for k in('#0','#1','x','r1','r2','r3')} for _ in range(240)]
def ident(b):
    f=tuple(ev(b,e) for e in PTS); s=json.dumps(b)
    if '#0' in s and '#1' in s: g=tuple(ev(b,{**e,'#0':e['#1'],'#1':e['#0']}) for e in PTS); return min(f,g,key=lambda t:[-1 if v is None else v for v in t])
    return f
S={w:J(f'{d}/learn/{w}_start.json') for w in W}; T={w:J(f'{d}/eval/{w}_truth.json') for w in W}; F={w:J(f'{d}/eval/{w}_fit.json') for w in W}; out={}
R=lambda w,s:[json.loads(l) for l in open(f'{d}/learn/{w}_resolve_{s}.jsonl')]
for arm,src in (('F',lambda w:w),('X',lambda w:nxt[w])):
    tab={}
    for w in W:
        s=src(w); P={o['id']:o for o in F[s]['learn']}; rows=R(w,s); assert [r['id'] for r in rows]==[o['id'] for o in S[s]['unanswered']]; k=[r for r in rows if r['best']]; ok=rep=right=0
        for r in k:
            z=replay(r['best']['solution']['term'],P[r['id']]['fit'],P[r['id']]['offset']); ok+=z is not None; rep+=z==r['best']['p']; right+=r['best']['p']==T[s]['problems'][r['id']]['judged']
        tab[w]={'failed':len(rows),'kept':len(k),'fits the shown terms':ok,'same next 14':rep,'right':right,'trials':sum(r['trials'] for r in rows),'fits':sum(r['fits'] for r in rows),'s':sum(r['work'] for r in rows)*ksec,'cpu':sum(r['cpu'] for r in rows)}
    out['re-solutions '+arm]=tab
G={}; led={}
for a in ('S','F','X','Splus','Flist','Long'):
    G[a]={}; led[a]={}
    for w in (Lw if a=='Splus' else W):
        u=J(f'{d}/learn/{w}_use_{a}.json'); E=u['eval']; want=[o['id'] for o in F[w]['eval']]; assert [r['id'] for r in E]==want and len(E)==120
        c=sum(r['p'] is not None and r['p']==T[w]['problems'][r['id']]['judged'] for r in E); bad=sum(r['p'] is not None for r in E)-c; G[a][w]=c/1.2
        hid={ident(h['body']) for h in T[w]['hidden']}; kn={ident(q['body']) for q in S[w]['library']}; p0={ident(q['body']) for q in S[w]['pool']}; p1={ident(q['body']) for q in u['pool']}; lb={ident(q['body']) for q in u['library']}; lack=hid-kn
        led[a][w]={'right':c,'wrong':bad,'added':u['added'],'new candidates':len(p1-p0),'lacking':len(lack),'listed at start':len(lack&p0),'listed now':len(lack&p1),'kept in library':len(lack&lb),'learn':S[w]['work']*ksec,'gen':u['generation_work']*ksec,'form':u['form_cpu'],'use':sum(r['a'] for r in E)*ksec}
def ci(v,seed):
    q=random.Random(seed); n=len(v); m=sorted(sum(v[q.randrange(n)] for _ in v)/n for _ in range(20000)); return round(m[500],2),round(m[19499],2)
def flip(v):                                                  # exact sign-flip chance, one-sided (sensitivity, outside the verdict)
    t=sum(v)-1e-9; return sum(sum(s*x for s,x in zip(z,v))>=t for z in itertools.product((1,-1),repeat=len(v)))/2**len(v)
D=lambda a,b,ws:[G[a][w]-G[b][w] for w in ws]
for n,a,b,ws in (('F-S','F','S',W),('F-S on H','F','S',H),('F-S on L','F','S',Lw),('F-X','F','X',W),('F-X on H','F','X',H),('F-X on L','F','X',Lw),('F-S+ on L','F','Splus',Lw),('X-S','X','S',W),('S+-S on L','Splus','S',Lw),('Flist-S','Flist','S',W),('Long-S','Long','S',W),('F-Long','F','Long',W)):
    v=D(a,b,ws); out[n]={'mean %p':round(sum(v)/len(v),2),'95%':ci(v,n),'worlds up':[sum(x>0 for x in v),len(v)],'per world':[round(x,1) for x in v],'sign flip p':round(flip(v),4)}
k1=out['F-S']['mean %p']>=4 and out['F-S']['95%'][0]>0 and out['F-S']['worlds up'][0]>=8 and out['F-S on L']['mean %p']>0 and out['F-S on L']['worlds up'][0]>=4; k2=out['F-X']['95%'][0]>0; k3=out['F-S+ on L']['95%'][0]>0 and out['F-S+ on L']['worlds up'][0]>=4
out['K1 K2 K3']=[k1,k2,k3]; out['arms']={a:{'H':[sum(v[q] for w,v in x.items() if w in H) for q in('right','wrong')],'L':[sum(v[q] for w,v in x.items() if w in Lw) for q in('right','wrong')],**{q:round(sum(v[q] for v in x.values()),1) for q in('added','new candidates','lacking','listed at start','listed now','kept in library','learn','gen','form','use')}} for a,x in led.items()}
dp={}
for w in W:
    for f,E in J(f'{d}/learn/{w}_deep.json').items():
        z=dp.setdefault(f,[0,0,0,0.0,0]); z[0]+=sum(r['p'] is not None and r['p']==T[w]['problems'][r['id']]['judged'] for r in E); z[1]+=sum(r['p'] is not None for r in E); z[2]+=sum(r['a'] for r in E)*ksec; z[3]+=sum(r['cpu'] for r in E); z[4]+=sum(r['unk'] is not None for r in E)
out['S with a larger budget: right, answered, evaluation s, cpu, memory stops']={f:[z[0],z[1],round(z[2]),round(z[3],1),z[4]] for f,z in dp.items()}
json.dump(out,open(f'{d}/recount.json','w'),indent=1)
for a,b in out.items(): print(a,json.dumps(b) if not isinstance(b,dict) or len(json.dumps(b))<900 else '\n  '+'\n  '.join(f'{x} {json.dumps(y)}' for x,y in b.items()))
