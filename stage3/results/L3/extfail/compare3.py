"""Best opening order of each set at equal numbers of opened tables (fast3.json). Used data; the order is picked per arm in the arm's favour, for the learned set as well."""
import json,collections,math
from paths import *
R=load('fast3.json'); X=load('sep_laws.json'); t=json.load(open(L3+'sep/sep_truth.json')); J={}; R20=set()
for s in t:
    for o in t[s]: J[o['id']]=o['judged']
    for r in json.load(open(SEP_RUNS+f'{s}.json'))['runs']:
        if r['arm']=='RESET-5' and r['factor']==1: R20|={x['id'] for x in r['tasks'] if x['p']==J[x['id']]}
hard={a for a in J if X[a]['cfin'] and not X[a]['laws']}
def at(n,c): return {a for a,(ok,o,u) in R[n].items() if ok and o<=c}-R20, sum(ok is False and o<=c for ok,o,u in R[n].values()), sum(min(o,c) for ok,o,u in R[n].values())/len(J)
def sign(a,b): n=a+b; return 1.0 if not n else min(1,2*sum(math.comb(n,k) for k in range(min(a,b)+1))/2**n)
base=[n for n in R if not n.startswith('random')]
for c in (3,5,10,20,30):
    print(f'== at most {c} tables')
    for n in sorted(base): s,w,z=at(n,c); print(f'   {n}: new {len(s)}, more than three lags {len(s&hard)}, wrong {w}, tables per problem {z:.1f}')
    L=max((n for n in base if n.startswith('learned')),key=lambda n:len(at(n,c)[0])); U=max((n for n in base if not n.startswith('learned')),key=lambda n:len(at(n,c)[0])); H=max((n for n in base if not n.startswith('learned')),key=lambda n:len(at(n,c)[0]&hard)); LH=max((n for n in base if n.startswith('learned')),key=lambda n:len(at(n,c)[0]&hard))
    A,B=at(L,c)[0],at(U,c)[0]; print(f'   all laws: {L} {len(A)} against best unlearned {U} {len(B)}: only learned {len(A-B)}, only unlearned {len(B-A)}, sign test {sign(len(A-B),len(B-A)):.3g}')
    A,B=at(LH,c)[0]&hard,at(H,c)[0]&hard; print(f'   more than three lags: {LH} {len(A)} against best unlearned {H} {len(B)}: only learned {len(A-B)}, only unlearned {len(B-A)}, sign test {sign(len(A-B),len(B-A)):.3g}')
    q=[(len(at(n,c)[0]),len(at(n,c)[0]&hard)) for n in R if n.startswith('random')]; g=at('learned | greedy',c)[0]; print(f'   random sets, greedy ({len(q)}): new {sorted(x[0] for x in q)}, more than three lags {sorted(x[1] for x in q)}; learned greedy {len(g)}, {len(g&hard)}')
