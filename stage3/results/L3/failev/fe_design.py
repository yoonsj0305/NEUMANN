"""Design facts behind the thresholds of the contract, with hidden terms, on H1-H5 only (a diagnosis, no arm of the test; L is not touched). Recomputed from scratch from the numbers of draft v0.1.
  python3 fe_design.py <dir with fit, truth, start files> <H1..H5>
ceiling: where the candidates come from x what selects among them, own solutions or true terms of the problems not solved rightly; dose: true terms of k unanswered problems, three nested draws;
candidates: hidden concepts the learner lacks, in the own list and in the list of the unchanged rule after the true terms are added."""
import sys,json,random
import fe_run as F, abs_lang as L
from fe_run import tt,con,sol,pool
d,w=sys.argv[1:3]; st=F.rd(f'{d}/{w}_start.json'); T=F.rd(f'{d}/{w}_truth.json'); fit=F.rd(f'{d}/{w}_fit.json'); raw=L.PROBE.raw
n2=dict(vars(L)); exec("def select(sols, C, detail=None):\n    S = [s for s in sols if ops(s.t) > 0]; cand = C\n    E = [[s.edges(c) for s in S] for c in C]\n"+F._b,n2); select=n2['select']
def true(o):
    p=T['problems'][o['id']]; s=o['fit']; j=1 if p['summed'] else 0; y=[b-a for a,b in zip(s,s[1:])] if j else s; off=o['offset']+j; n=range(3,len(y))
    return L.Solution(tt(p['term']),{'x':[off+i for i in n],'r1':[y[i-1] for i in n],'r2':[y[i-2] for i in n],'r3':[y[i-3] for i in n]})
solved=lambda lg:sum(r['p']==T['problems'][r['id']]['judged'] for r in F.panel(fit['eval'],lg))
S=[sol(p) for p in st['solutions']]; ans={r['id']:r['p'] for r in st['rows']}; Q=[true(o) for o in fit['learn'] if ans[o['id']]!=T['problems'][o['id']]['judged']]; U=[true(o) for o in fit['learn'] if ans[o['id']] is None]
own,wide=pool(S),pool(S+Q); out={'world':w,'ceiling':{'own list, own':solved(select(S,own)),'own list, own+true':solved(select(S+Q,own)),'own list, true only':solved(select(Q,own)),'wide list, own':solved(select(S,wide)),'wide list, own+true':solved(select(S+Q,wide))},'dose':{}}
for j in range(3):
    o=list(range(len(U))); random.Random(f'dose|{w[1:]}|{j}').shuffle(o)
    for k in (4,8,12,16): out['dose'].setdefault(str(k),[]).append(solved(L.form(S+[U[i] for i in o[:k]])))
out['dose']['all']=[solved(L.form(S+U))]; have={raw(c['body']) for c in con(st['library'])}; miss={raw(tt(h['body'])) for h in T['hidden']}-have
out['candidates']=[len(miss),len(miss&{raw(c['body']) for c in own}),len(miss&{raw(c['body']) for c in pool(S+U)})]; print(json.dumps(out),flush=True)
