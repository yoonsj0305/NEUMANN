import json,gzip,collections,sys
from cascade import *; from solved import *
X=load('laws.json'); Wt=load('witness.json'); fit=json.load(gzip.open(B+'fit.json.gz')); S,seen=W.levels()
O={o['id']:(g,k,o) for g in E_ for k in fit[g] for o in fit[g][k]} if False else {o['id']:(g,k,o) for g in fit if g[0]=='E' for k in fit[g] for o in fit[g][k]}
full=lambda a: O[a][2]['fit']+tr[O[a][0]]['problems'][a]['judged']
tgt=[a for a in X if X[a]['side']=='eval' and X[a]['cfin'] and not Wt[a]['laws']]; un=[a for a in tgt if a not in RES]
print('C-finite without a 3-lag form:',len(tgt),'unsolved',len(un))
F={a:factors(X[a]['cfin']) for a in X if X[a]['cfin']}
print('irreducible factors in the unsolved:',collections.Counter(f for a in un for f,m in F[a]).most_common(14))
big=[a for a in un if any(len(f)-1>3 for f,m in F[a])]; print('with an irreducible factor of degree above 3:',len(big))
now={(1,)}
r0=[a for a in tgt if reach(full(a),O[a][2]['offset'],now,S,seen)]; print('check, today\'s template only:',len(r0))
ora={}
for a in tgt:
    q=reach(full(a),O[a][2]['offset'],products(F[a]),S,seen)
    if q: ora[a]=q
print('any divisor of its own law as template (upper bound):',len(ora),'of these unsolved',len([a for a in ora if a not in RES])); 
print('templates:',collections.Counter(t for q in ora.values() for t in q[0]).most_common(20))
json.dump({a:[list(map(list,q[0])),q[1]] for a,q in ora.items()},open('cascade_oracle.json','w'))
