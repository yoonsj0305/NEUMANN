import pickle,numpy as np
K={**pickle.load(open("/tmp/n4_0.pkl","rb")),**pickle.load(open("/tmp/n4_1.pkl","rb"))}; W=[]; [W.append(k) for _,k in K if k not in W]; R=sorted({r for r,_ in K}); top={r:max(max(K[r,w]["bits"]) for w in W) for r in R}
for w in W:
    b=np.array([[x/top[r] for x in K[r,w]["bits"]] for r in R]); hit=[]; 
    for r in R:
        for lg in K[r,w]["logs"]: z=[t for t,v,_ in lg if v>=.97*top[r]]; hit.append(z[0] if z else np.nan)
    f=[max(z["child_full"] for z in K[r,w]["causes"]) for r in R]; print(f"{w:28} bits of the best {b.mean():.3f} single start | reached 97% {np.isfinite(hit).sum()}/30, median time {np.nanmedian(hit):.2f}s | tries {np.mean([K[r,w]['tries'] for r in R]):.0f} | hidden heart on unseen, story told: mean F1 {np.mean(f):.3f}, >=.8: {sum(v>=.8 for v in f)}/10")
