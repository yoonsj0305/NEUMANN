import sys,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from eye import *
T=time.process_time(); N=Eye("N"); cn=time.process_time()-T; T=time.process_time(); L=Eye("L"); cl=time.process_time()-T; print("taught by dreams: cpu N",round(cn,1),"L",round(cl,1),"loss",round(N.l,2),round(L.l,2),flush=True)
ways={"by hand":from_rest,"network":by_eye(N),"linear":by_eye(L)}; ways["hand or network"]=lambda S,q,r:(from_rest if r.random()<.5 else ways["network"])(S,q,r); lim=float(sys.argv[1]); tot={k:[] for k in ways}
for rec in DEV:
    x=signal(rec); b=beats(rec); 
    for k,p in ways.items():
        o=[]
        for seed in range(3): Sc=Beats(x); cur,info=explain(Sc,p,lim,seed=seed,most=6); o.append((max([match(Sc.t[c.kind>=0],b) for c in cur.C] or [0]),info["bits"],len(cur.C),info["stat"].get("new",[0,0])[0]))
        tot[k]+=o; print(rec,k,[(float(a),b_,c,d) for a,b_,c,d in o],flush=True)
for k,v in tot.items(): print(k,"mean F1 of the hidden heart",round(float(np.mean([z[0] for z in v])),3),"found (0.8)",sum(z[0]>=.8 for z in v),"of",len(v),"bits",round(np.mean([z[1] for z in v])))
