"""Open homes: the same loop on causes that go on and off."""
import sys; sys.path[:0]=["/home/claude/neumann/stage3/whole"]; from whole import *; import levels as V; from origin import origin,purity; from score import real,total as tally
T=Tongue("own"); R={}
for h in sys.argv[2:]:
    ev,t0,end,s0=V.load(h); n=ev.Y.shape[1]; lev=V.after(ev); Sc=V.Levels(ev,0,end,lev); Su=V.Levels(ev,end,ev.n,lev,Sc)
    for nm,k,lim in(("eye alone",dict(T=None),float(sys.argv[1])),("both ways",dict(T=T),float(sys.argv[1])),("eye alone, longer",dict(T=None),1.6*float(sys.argv[1]))):
        st,i=whole(Sc,V.from_rest,lim,near=0,most=20,rounds=1,**k); C=[c.copy() for c in st.C]; [setattr(c,"there",None) for c in C]; D,rest=says(Su,C); M,X=V.traces(ev,Su,end,D); f=[float(round(v,2)) for v in tally(real(h,ev,t0,X,M,s0,n))]; R.setdefault(nm,[]).append((f,total(st),i["cpu"])); print(h,nm,"real/agree/nothing",f,"bits",round(total(st)),"cpu",round(i["cpu"],1),i["stat"],flush=True)
        if nm=="both ways": print("    ",[(np.round(c.make).astype(int).tolist(),str(c.rule.laws[q].show()[0])[:150]) for c in st.C if c.rule for q in c.rule.laws][:3])
for k,v in R.items(): print(k,np.round(np.sum([z[0] for z in v],0),2),"bits",round(sum(z[1] for z in v)),"cpu",round(sum(z[2] for z in v),1))
