"""Recompute comparators from compact projections of original task-level GitHub logs."""
import json,pathlib
P=pathlib.Path(__file__).resolve().parent
sources={}
for j in json.loads((P/'historical_rows.json').read_text()):
    sources[j['path']]=j['rows']
def get(ar,task,arm):
    return sources[f'stage3/results/L3/ar{ar}/runs/{task}_{arm}.json']
def stat(rows):
    return dict(n=len(rows),correct=sum(r['verdict']=='VERIFIED' for r in rows),wrong=sum(r['verdict']=='WRONG' for r in rows),cpu=round(sum(r['cpu'] for r in rows),3))
def pair(a,b):
    assert [r['id'] for r in a]==[r['id'] for r in b]
    c=[(x,y) for x,y in zip(a,b) if x['verdict']==y['verdict']=='VERIFIED']
    return dict(a=stat(a),b=stat(b),common_n=len(c),common_cpu_a=round(sum(x['cpu'] for x,y in c),3),common_cpu_b=round(sum(y['cpu'] for x,y in c),3),a_only=[x['id'] for x,y in zip(a,b) if x['verdict']=='VERIFIED' and y['verdict']!='VERIFIED'],b_only=[x['id'] for x,y in zip(a,b) if x['verdict']!='VERIFIED' and y['verdict']=='VERIFIED'])
out={}
for ar,task,arms in [(50,'S16',['Q49','G50']),(52,'S18',['Q49','G52'])]:
    for arm in arms:
        for typ in ['NEW','DEP','ALL']:
            keep=lambda l:[r for r in l if typ=='ALL' or ((r['type']=='DEP')==(typ=='DEP'))]
            out[f'AR{ar}/{arm}/{typ}']=pair(keep(get(ar,task,arm)),keep(get(ar,task,'Q49NOLIB')))
for arm in ['MLREMOVE','STD','NOLAYER','FIX','HUMAN']:
    out[f'AR58/ML_vs_{arm}']=pair(get(58,'REL','ML'),get(58,'REL',arm))
out['AR58/ML_vs_MLREMOVE_latter']=pair(get(58,'REL','ML')[37:],get(58,'REL','MLREMOVE')[37:])
(P/'historical_summary.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
