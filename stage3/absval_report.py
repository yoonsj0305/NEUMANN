"""Tables of ABSVAL from the output of absval_controls.py.   python3 absval_report.py <json>
Intervals: 20,000 resamples of the groups, percentile 95%.   N none, S short rules nobody learned, M laws of the own answers, A ABS, T Stitch"""
import json, math, random, statistics as st, sys
X=json.load(open(sys.argv[1])); B=(20,10,3,1); NS=(10,20,40,80)
G={k:[g for g in X if g[0]==k] for k in 'WUE'}; q={'W':.45,'U':.45,'E':.25}; w={'W':.03,'U':.03,'E':.13}
def boot(x,f=st.mean,seed='ABSVAL',R=20000):
    r=random.Random(seed); n=len(x); v=sorted(f([x[r.randrange(n)] for _ in range(n)]) for _ in range(R)); return v[int(.025*R)],v[int(.975*R)-1]
gm=lambda x: math.exp(st.mean(math.log(v) for v in x))
c=lambda g,a,n,i: X[g]['cells'][f'{a}|{0 if a in "NS" and a in ("N","S") else n}'][i]
acq=lambda g,a,n: X[g]['acq'][f'{a}|{0 if a in ("N","S") else n}']
pct=lambda g,a,n,i,key='ok': 100*sum(c(g,a,n,i)[key])/X[g]['m']
def line(d): lo,hi=boot(d); return f"{st.mean(d):+.1f} [{lo:+.1f}, {hi:+.1f}] {sum(x>0 for x in d)}/{len(d)}"
for k in 'WUE':
    m=sum(X[g]['m'] for g in G[k]); print(f"\n===== {k}: {len(G[k])} groups, {m} problems, n=80; budgets {B}")
    for a in ('N','S','M','SM','A','T','SMA','SMT'):
        print(f"  {a:4s} solved",[sum(sum(c(g,a,80,i)['ok']) for g in G[k]) for i in range(4)],'wrong',[sum(sum(c(g,a,80,i)['wr']) for g in G[k]) for i in range(4)],'eval cost',[round(sum(c(g,a,80,i)['cost'] for g in G[k])) for i in range(4)],'acquisition',round(sum(acq(g,a,80) for g in G[k])))
    print("  contributions, percentage points of solved")
    for name,a,b in (('search order        S - N','S','N'),('law reuse          SM - S','SM','S'),('abstraction      SMA - SM','SMA','SM'),('Stitch           SMT - SM','SMT','SM'),('ABS over Stitch SMA - SMT','SMA','SMT'),('all              SMA - N','SMA','N')):
        print('   ',name,' | '.join(f"{B[i]}s {line([pct(g,a,80,i)-pct(g,b,80,i) for g in G[k]])}" for i in (0,2,3)))
    print("  the same for wrong answers:",' | '.join(f"{n} {B[i]}s {line([pct(g,a,80,i,'wr')-pct(g,b,80,i,'wr') for g in G[k]])}" for n,a,b in (('SMA-SM','SMA','SM'),('SMT-SM','SMT','SM')) for i in (0,2)))
    print("  EQUAL TOTAL BUDGET (learning + solving, per group), ABS with n=80. Solved %, and total of the baseline relative to ABS. The baseline takes")
    print("  the smallest budget step whose total is at least that of ABS (favours the baseline), then the largest step that costs at most as much")
    for i in range(4):
        print(f"   ABS solving at {B[i]} s: solved {st.mean(pct(g,'A',80,i) for g in G[k]):.1f}, total per group {st.mean(acq(g,'A',80)+c(g,'A',80,i)['cost'] for g in G[k]):.0f}")
        for base in ('N','S','SM','T'):
            for side in ('at least','at most'):
                d=[];r=[];p=[]
                for g in G[k]:
                    ta=acq(g,'A',80)+c(g,'A',80,i)['cost']; o=[(acq(g,base,80)+c(g,base,80,j)['cost'],j) for j in range(4)]; z=[x for x in o if (x[0]>=ta if side=='at least' else x[0]<=ta)]
                    if not z: continue
                    tb,j=min(z) if side=='at least' else max(z); d.append(pct(g,'A',80,i)-pct(g,base,80,j)); r.append(tb/ta); p.append(pct(g,base,80,j))
                if len(d)==len(G[k]): print(f"      {base:2s} {side:8s} the same total: solved {st.mean(p):.1f}, total x{st.mean(r):.2f}, ABS - {base} {line(d)}")
                else: print(f"      {base:2s} {side:8s} the same total: such a step exists in {len(d)}/{len(G[k])} groups only, not compared")
    print("  COST CURVE: least evaluation cost at quality q, relative to baseline; experience n = 10, 20, 40, 80; and with learning included")
    def star(g,a,n,life):
        v=[c(g,a,n,i)['cost']+(acq(g,a,n) if life else 0) for i in range(4) if sum(c(g,a,n,i)['ok'])>=q[k]*X[g]['m'] and sum(c(g,a,n,i)['wr'])<=w[k]*X[g]['m']]; return min(v) if v else None
    for a in ('M','SM','A','T','SMA','SMT'):
        for base in ('N','S','SM') if a in('SMA','SMT') else ('N',):
            row=[]
            for n in NS:
                v=[(lambda x,y: x/y if x and y else None)(star(g,base,n,False),star(g,a,n,False)) for g in G[k]]; v=[x for x in v if x]
                if len(v)==len(G[k]): lo,hi=boot(v,gm); row.append(f"n={n} {gm(v):.2f} [{lo:.2f}, {hi:.2f}]")
                else: row.append(f"n={n} defined {len(v)}/{len(G[k])}")
            v=[(lambda x,y: x/y if x and y else None)(star(g,base,80,base not in('N','S')),star(g,a,80,True)) for g in G[k]]; v=[x for x in v if x]
            cold=f"{gm(v):.2f} [{boot(v,gm)[0]:.2f}, {boot(v,gm)[1]:.2f}]" if len(v)==len(G[k]) else f"defined {len(v)}/{len(G[k])}"
            print(f"    {a} against {base}: ",'; '.join(row),'| learning included, n=80:',cold)
