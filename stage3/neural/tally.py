"""scorer side of the prototype: opens the truth. python3 tally.py <truth dir> <out dir> <world>..."""
import sys,json
t,d=sys.argv[1:3]; W=sys.argv[3:]; J=lambda f:json.load(open(f)); R={w:J(f'{d}/{w}.json') for w in W}; T={w:J(f'{t}/{w}_truth.json')['problems'] for w in W}; n=sum(len(next(iter(R[w]['arms'].values()))['eval']) for w in W)
for s in R[W[0]]['arms']:
    g=lambda f:[f(R[w]['arms'][s],T[w]) for w in W]; ok=g(lambda a,q:sum(r['p']==q[r['id']]['judged'] for r in a['eval'])); bad=g(lambda a,q:sum(r['p'] is not None and r['p']!=q[r['id']]['judged'] for r in a['eval'])); x=lambda k:sum(g(lambda a,q:a.get(k,0)))
    print(f"{s:18s} right {sum(ok)}/{n} {ok} wrong {sum(bad)} | eval cpu/problem {x('eval cpu')/n:.3f} grow cpu {x('grow cpu'):.0f} tune cpu {x('tune cpu'):.0f} woven for learning {x('woven for learning')} right {sum(g(lambda a,q:sum(p==q[i]['judged'] for i,p,_ in a.get('woven',[]))))} concepts {sum(g(lambda a,q:len(a['library'])))}")
