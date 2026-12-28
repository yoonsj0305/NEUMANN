"""python3 tallydesign.py   what the proposed changes did on the true systems"""
import json,glob,numpy as np
R=[json.load(open(f)) for f in sorted(glob.glob("run/design_*.json"))]; W=["found_tuning","found_structure","asked_structure","random_structure","blind_structure","oracle_tuning","oracle_structure"]
print("system".ljust(30)+"as it is "+" ".join(w[:15].rjust(16) for w in W)+"   used by found_structure; readings; disagreement chosen/random")
for r in R: print(f"{r['system'][:26]:27s}{r['seed']} {r['asis'][0]:8.3f} "+" ".join("%16.3f"%r[w]["true"] for w in W)+f"   {r['found_structure']['used']:.2f}  {r['found_model']['others']+1}  {max(r['ask']['disagreement']):.2f}/{r['ask']['disagreement'][r['ask']['random']]:.2f}")
new={"motor with load","gene that holds itself back","three in a row","oven that glows"}
for nm,S in(("all",R),("seen while building",[r for r in R if r["system"] not in new]),("not seen",[r for r in R if r["system"] in new])):
    if not S: continue
    g=lambda w:np.exp(np.mean([np.log(r[w]["true"]/r["asis"][0]) for r in S])); print(f"{nm} ({len(S)}): error left, against the system as it is: "+", ".join(f"{w} {g(w):.2f}" for w in W))
print("structure better than tuning on the true system:",sum(r["found_structure"]["true"]<r["found_tuning"]["true"] for r in R),"of",len(R),"; than the best tuning with the true equations:",sum(r["found_structure"]["true"]<r["oracle_tuning"]["true"] for r in R),"; worse than leaving it alone:",sum(r["found_structure"]["true"]>r["asis"][0] for r in R),"; blind worse than alone:",sum(r["blind_structure"]["true"]>r["asis"][0] for r in R))
print("found better than blind:",sum(r["found_structure"]["true"]<r["blind_structure"]["true"] for r in R),"; expected against true, mean abs log:",np.mean([abs(np.log(r["found_structure"]["expected"]/r["found_structure"]["true"])) for r in R]).round(2))
print("a new record missed (median): before",np.median([r["asked_model"]["new_before"] for r in R]),"after the chosen one",np.median([r["asked_model"]["new"] for r in R]),"after a random one",np.median([r["random_model"]["new"] for r in R]),"; chosen better in",sum(r["asked_model"]["new"]<r["random_model"]["new"] for r in R))
print("used above 1.1:",[(r["system"],r["seed"],w,round(r[w]["used"],2)) for r in R for w in W if r[w]["used"]>1.15])
print("model error (found / blind), median:",np.median([r["found_model"]["err"] for r in R]),np.median([r["blind_model"]["err"] for r in R]))
for r in R: print(r["system"],r["seed"],"|",r["found_structure"]["what"])
