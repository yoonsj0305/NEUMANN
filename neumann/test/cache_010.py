"""Build ONLY from a locally generated trusted cache. Match the published 0.9 cohort."""
from life import others
import json,os,pickle,sys
path=others.CACHE
with open(path,'rb') as f: data=pickle.load(f)
others.CACHE=path+'.aligned'
with open(others.CACHE,'xb') as f:pickle.dump([p for p in data if p['id']!='bio BIOMD0000000913'],f)
for key,f,k in [('life','L_awake_life','L'),('sealed','sealed_L_sleep__20','R')]:
    P=others.load(key)
    assert [p['id'] for p in P]==[r['id'] for r in json.load(open('run/w09/'+f+'.json'))[k]]
    print(key,len(P))
