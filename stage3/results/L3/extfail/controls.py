import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from paths import *
from learned import *
ev=[a for a in X if X[a]['side']=='eval']; TL={g:templates(json.load(open(RR+f'learn_{g}.json'))['RESET']['tasks']) for g in E}
def strip(c):
    c=list(c)
    while c and c[-1]==0: c.pop()
    return tuple(c)
lag=lambda k: {strip(v[:3]) for v in S[k] if v[3]==0 and v[4]==0 and any(v[:3])}
s0,s1=lag(0),lag(0)|lag(1); print('unlearned templates of 0 operations',sorted(s0)); print('of at most 1 operation',len(s1),sorted(s1))
def rnd(T,seed):
    r=random.Random(seed); pool=sorted(set().union(*[lag(k) for k in range(5)])-{(1,)}); out={(1,)}
    for t in sorted(T-{(1,)}):
        z=next(k for k in range(5) if (tuple(t)+(0,)*(5-len(t))) in S[k]) if (tuple(t)+(0,)*(5-len(t))) in seen else 4
        same=sorted(lag(z)-out-{(1,)}) if z<5 else pool; out.add(r.choice(same or pool))
    return sorted(out)
def show(name,Tf,kmax=3,steps=2):
    r={a:run(a,Tf(X[a]['g']),kmax,steps) for a in ev}; ok={a for a in ev if r[a][0]}; bad={a for a in ev if r[a][0] is False}
    print(f"{name}: right {len(ok)}, wrong {len(bad)}; new against the engine at 20 s {len(ok-RES)} by group {[sum(X[a]['g']==g for a in ok-RES) for g in E]}, against every arm {len(ok-ANY)}; templates {sum(len(Tf(g)) for g in E)/5:.0f}, residuals opened per problem {sum(x[1] for x in r.values())/len(r):.0f}",flush=True); return ok
show("today's template, 2 steps",lambda g:[(1,)]); show("today's template, 4 steps",lambda g:[(1,)],3,4)
A=show('own 80 problems',lambda g:sorted({(1,)}|set(TL[g])))
for s in (1,2,3): show(f'random templates, same number and size as own 80, draw {s}',lambda g:rnd(set(TL[g]),f'{g}{s}'))
Bk=show('other four groups',lambda g:sorted({(1,)}|set().union(*[set(TL[h]) for h in TL if h!=g])))
for s in (1,2,3): show(f'random templates, same number and size as the other four groups, draw {s}',lambda g:rnd(set().union(*[set(TL[h]) for h in TL if h!=g]),f'{g}o{s}'))
Z=show('unlearned: every lag alone',lambda g:sorted(s0)); C1=show('unlearned: every template of at most 1 operation',lambda g:sorted(s1))
print('learned (other four groups) but not unlearned<=1:',len(Bk-C1-RES),'; unlearned<=1 but not learned:',len(C1-Bk-RES))
json.dump({'own':sorted(A-RES),'others':sorted(Bk-RES),'unlearned1':sorted(C1-RES),'unlearned0':sorted(Z-RES)},open('controls.json','w'))
