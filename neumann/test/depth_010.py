"""Audit the saved dependency DAG against both reference trajectories, without updating the store."""
from life import others
import json
tasks={p['id']:p for p in others.load('life')}
for seed in range(5):
    d=json.load(open(f'run/w10/lived{seed}/store.json'))['facts']
    nodes=d['sayings'];verified={};full={}
    for r in nodes:
        k=r['seen'];p=tasks[k];E=r['laws']
        scores=others.rights(p,E)
        known=[v for v,e in zip(scores,E) if e]
        if known and max(known)<.03:
            verified[k]=1+max([verified.get(t,0) for t in r['owes']]+[0])
            if len(known)==p['d']:full[k]=1+max([full.get(t,0) for t in r['owes']]+[0])
    print(seed,len(nodes),max(r.get('depth',0) for r in nodes),len(verified),max(verified.values(),default=0),len(full),max(full.values(),default=0))
