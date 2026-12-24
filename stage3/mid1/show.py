import json,sys
for f in sys.argv[1:]:
    R=[json.loads(l) for l in open(f)]; A={}
    for r in R: A.setdefault(r['arm'],[]).append(r)
    for a,q in A.items(): print(f,a,len(q),'right',sum(r['v']==1 for r in q),'wrong',sum(r['v']==0 for r in q),'silent by rule (would be right / wrong)',sum(r['v']==-3 for r in q),sum(r['v']==-2 for r in q),'cpu',round(sum(r['cpu'] for r in q)),'tests %.1e'%sum(r['tests'] for r in q))
