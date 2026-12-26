"""Box-0 as frozen in CONTRACT.md. The surroundings are given (a ceiling). From problem a: what an unknown thing answered. In problem b: does the concept foretell what a never showed, and better than a concept of something else would?"""
from predict import *; from lib2 import *; from static2x import things
TH=[]
for r in R:
    w=r["world"]; p,W_,M,Z,X,A=own(w); m,P0=learn_(A); ops=[a for a in m]; t=things(w,p,W_,Z)
    if t: speak(m,P0); B=Bench2(X); C=Combos(B); TH+=[dict(z,world=w,prog=C.best(z["Ta"]),words=dict(MADE)) for z in t]; print(w,len(t),"cpu",round(time.process_time()),flush=True)
ALLQ=sorted({u for z in TH for u in z["Tb"]},key=lambda u:(len(u),u)); forget()
for z in TH: G.UNARY.update(z["words"]); z["run"]={u:G.safe(z["prog"][0],u,[]) if z["prog"][0] is not None else None for u in ALLQ}; [G.UNARY.pop(k) for k in z["words"]]
PR={k:{} for k in("memory","known combinations","linear","network")}; N={"linear":Learner_(0),"network":Learner_(48)}
for i,z in enumerate(TH):
    PR["memory"][i]=dict(zip(ALLQ,near(z["Ta"],ALLQ))); PR["known combinations"][i]=z["run"]
    for k in N: PR[k][i]=dict(zip(ALLQ,N[k].say(N[k].fit(z["Ta"]),ALLQ)))
out=[]
for j,z in enumerate(TH):
    Q={u:v for u,v in z["Tb"].items() if u not in z["Ta"]}; q=dict(world=z["world"],thing=z["k"],a=z["a"],b=z["b"],inside=z["inside"],seen=len(z["Ta"]),asked=len(Q),values=len(set(Q.values())),fits=round(z["prog"][1],2),arms={})
    for k in PR:
        f=lambda i:sum(PR[k][i].get(u)==v for u,v in Q.items())/len(Q); own_=f(j); oth=[f(i) for i in range(len(TH)) if TH[i]["world"]!=z["world"]]; q["arms"][k]=dict(right=round(own_,3),best_other=round(max(oth),3),mean_other=round(float(np.mean(oth)),3),rank=1+sum(o>=own_ for o in oth),of=len(oth)+1)
    out.append(q); print(q["world"],q["thing"],q["inside"],(q["a"],"->",q["b"]),"seen",q["seen"],"asked",q["asked"],"values",q["values"],"| program fits what was seen",q["fits"],"|",{k:(v["right"],v["best_other"]) for k,v in q["arms"].items()},flush=True)
json.dump(out,open(B_+"/run/box0.json","w")); good=lambda v:v["right"]>=2*v["best_other"] and v["right"]>=v["best_other"]+.1
T={(q["world"],q["thing"]) for q in out}; print("things",len(T),"directions",len(out)); 
for k in PR: print(f"{k:20s} things foretold {len({(q['world'],q['thing']) for q in out if good(q['arms'][k])})} directions {sum(good(q['arms'][k]) for q in out)} | of things with something unknown inside {len({(q['world'],q['thing']) for q in out if good(q['arms'][k]) and q['inside']!='known'})} of {len({(q['world'],q['thing']) for q in out if q['inside']!='known'})} | first among all concepts {sum(q['arms'][k]['rank']==1 for q in out)} | mean right {np.mean([q['arms'][k]['right'] for q in out]):.2f} other {np.mean([q['arms'][k]['mean_other'] for q in out]):.2f}")
print("any",len({(q['world'],q['thing']) for q in out if any(good(v) for v in q['arms'].values())}),"cpu",round(time.process_time()))
