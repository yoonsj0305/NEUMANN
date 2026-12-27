"""Is "random does as well" only an effect of small tables? Random middles again, counting a hit only with at least m places. Explanation only."""
from after import *
for m in(8,20,30,50):
    tot=0.
    for w,C,hs,posed,sb,so in W:
        nd=[h for h in hs if any(i not in sb and i in so for i in callers(C,posed,h))]; F={h:fam(h,C) for h in nd}; Z=[[(tuple(u),tuple(v)) for u,v in z["table"]] for z in json.load(open(f"{H}/run/R_w{w}.json"))["chosen"]]; s=[{h for h in nd if len(T)>=m and any(all(f(u)==v for u,v in T) for f in F[h])} for T in Z]; r=random.Random(9); tot+=sum(len(set().union(*r.sample(s,10))) for _ in range(2000))/2000
    print("at least",m,"places: mean distinct needed principles %.1f of 18"%tot)
