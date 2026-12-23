from paths import *
import json,gzip,collections
B=L3+'abs/'; RR=ABS_RUNS
tr=json.load(gzip.open(B+'truth.json.gz')); E=[f'E{i}' for i in range(1,6)]
arms=collections.defaultdict(set)
def add(name,n,g,rows):
    for r in rows:
        for i,b in enumerate((20,10,3,1)):
            if r['p'][i]==tr[g]['problems'][r['id']]['judged']: arms[name,n,b].add(r['id'])
for g in E:
    for f in('eval','law'):
        for e in json.load(open(RR+f'{f}_{g}.json')): add(e['arm'],e['n'],g,e['rows'])
for p in json.load(open(RR+'long.json'))['panels']: add('LONG-'+p['arm'],p['n'],p['group'],p['rows'])
RES=arms['RESET',0,20]; ANY=set().union(*arms.values())
