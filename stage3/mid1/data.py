"""Writes the 250 list functions as plain numbers for the solver. python3 data.py dev|d0 > file. dev = the 50 development tasks of AR59b (for finding faults), d0 = the 200 of the gate."""
import json,sys
A='../results/L3/ar59/'; sp=json.load(open(A+'LISTFN_SPLIT.json')); ks=[k for k in sp if isinstance(sp[k],list)]; ids=sp['eval' if sys.argv[1]=='d0' else [k for k in ks if k!='eval'][0]]
p=lambda s:(lambda v:v if isinstance(v,list) else [v])(json.loads(s))
for i in ids:
    E=json.load(open(A+f'listfn/{i}.json'))['examples'][:32]; print(i,len(E))
    for e in E: x,y=p(e['input']),p(e['target']); print(len(x),*x,len(y),*y)
