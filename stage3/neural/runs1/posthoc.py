"""after the verdict, outside it: hidden concepts the learner lacked at the start and holds in the grown library. python3 posthoc.py <run dir>"""
import sys,json,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..')); import abs_lang as L
d=sys.argv[1]; J=lambda f:json.load(open(f)); tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t); raw=lambda c:L.PROBE.raw(tt(c['body'])); N={}; lack=0
for i in range(1,11):
    T=J(f'{d}/truth/T{i}_truth.json'); R=J(f'{d}/out/T{i}.json')['arms']; own={raw(c) for c in R['own:engine:1']['library']}; hid={raw(h) for h in T['hidden']}; lack+=len(hid-own)
    for a in R:
        q=N.setdefault(a,[0,0,0,0]); q[0]+=len(hid&{raw(c) for c in R[a]['library']}); w=R[a].get('woven',[]); q[1]+=len(w); q[2]+=sum(p==T['problems'][k]['judged'] for k,p,_ in w); q[3]+=sum(r['by']=='weave' and r['p']==T['problems'][r['id']]['judged'] for r in R[a]['eval'])
print('hidden concepts',80,'lacking at the start',lack); print('arm: hidden concepts held, laws added for learning, right among them, evaluation problems solved by the weave')
for a,q in N.items(): print(a,q)
