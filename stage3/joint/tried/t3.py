import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint/tried"); from s3 import *; import pickle
H_=pickle.load(open("/tmp/h15.pkl","rb")); o={True:[0,0],False:[0,0]}; tried=[0,0]
for rec,(r,C,S,D) in H_.items():
    x=signal(rec); b=beats(rec); m,_=classic(x); m2,_=classic(x,True)
    lo,hi=(0,40) if rec=="a54" else (40,60)                                                      # a54 is marked only up to the 40th second
    for z,c,d in zip(r["causes"],C,D):
        t=(np.flatnonzero(d.kind>=0)/FS+40) if lo else np.flatnonzero(c.kind>=0)/FS; lags=[0.]+[s*q[0]/FS for q in c.parts for s in(1,-1)]; cut=lambda v:np.asarray(v)[(np.asarray(v)>=lo)&(np.asarray(v)<hi)]
        if rec=="a54": t=t[t<=b.max()+.1]; cut=lambda v:np.asarray(v)[np.asarray(v)<=b.max()+.1]
        ok=max(float(match(t+g+e,cut(v))) for v in(b,m,m2) for g in lags for e in(0,-.04,.04)); p=.5*np.log2(max(c.n,2))*(2+12*2*c.make.shape[1]/LEN)+16; s=z["support"]==1 and z["unseen"]>p; o[s][0]+=1; o[s][1]+=ok>=.8
        if rec=="a54" or (s and ok<.8): print(rec,"sure" if s else "open","n",c.n,"a minute",z["per"],"best match with either heart",ok)
print("15 records, together: sure",o[True],"open",o[False]); f=[max(z["child_full"] for z in r["causes"]) for r,*_ in H_.values()]; print("hidden heart >=.8",sum(v>=.8 for v in f),"mean",round(np.mean(f),3),"classic",sum(r["classic"]>=.8 for r,*_ in H_.values()),"ica",sum(r["ica"]>=.8 for r,*_ in H_.values()))
