from bed import *
import sys
B=bed(sys.argv[1]); P=Uni(laws("life") if len(sys.argv)<3 else []); K={}
for r in B:
    S=[o["m"]+r["ln"]*(o["num"]-o["ties"])+P(o["L"],r["d"]) for o in r["O"]]; t=[(j,q) for j,q in enumerate(r["O"]) if q["true"]]; g=[(S[j],j) for j,o in enumerate(r["O"]) if not o["true"]]; s,i=min(g); o=r["O"][i]
    if not t: k="no truth"
    else:
        j,q=t[0]; ok=o["off"]<.03
        k="right" if ok else "truth misfit" if q["f"]>1.4*r["n"] else "truth itself off" if q["off"]>=.03 else "truth better: not found" if S[j]<s-.5 else "truth no better"
    K.setdefault(k,[]).append((r["id"].replace("BIOMD0000",""),round(S[t[0][0]]-s,1) if t else 0,round(o["f"]/r["n"],2),round(r["cpu"]),round(o["off"],2)))
for k,v in K.items(): print(k,len(v),v if k!="right" else "")
print(sum(r["cpu"] for r in B))
