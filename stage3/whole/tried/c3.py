"""Scenes with planted laws, fresh seeds, once. The weaker cause fades for 8 of every 20 seconds: do its events there still get found? Arms at the same time for the search; what thinking costs is added and shown."""
import sys,json; sys.path[:0]=["/home/claude/neumann/stage3/whole"]; from whole import *; import made; sys.path.append(HW+"/../joint"); from eye import by_eye,Plain
import beats as B; P_=by_eye(Plain()); ops=sys.argv[3]; T=Tongue(ops); R={}
arms=dict(own=(("eye alone",dict(T=None),0),("one way",dict(T=T,two=False),0),("both ways",dict(T=T),0),("both ways, order of waits shuffled",dict(T=T,wrong=1),0)),people=(("both ways, 13 human operations",dict(T=T),0),))[ops]
for s in range(int(sys.argv[1]),int(sys.argv[2])):
    x,E,Lw=made.scene(s,60,weak=1.4,fade=float(sys.argv[4])); cut=40*B.FS; X=B.together(x,cut); Sc,Su=B.Beats(X[:,:cut]),B.Beats(X[:,cut:]); a=[e[e<40] for e in E]; b=[e[e>=40]-40 for e in E]
    for nm,k,h in arms:
        one.HUMAN=bool(h); st,i=whole(Sc,P_,3. if "twice" in nm else 1.5,**k); f=lambda S,c,e:max(float(B.match(S.t[c.kind>=0]+o,e)) for o in(-.06,-.04,-.02,0,.02,.04,.06)); M=[[f(Sc,c,e) for e in a] for c in st.C]
        dim=lambda t:(t%20)>=12; z=max(st.C,key=lambda c:f(Sc,c,a[1])) if st.C else None; o=max((-.06,-.04,-.02,0,.02,.04,.06),key=lambda o:B.match(Sc.t[z.kind>=0]+o,a[1])); t=Sc.t[z.kind>=0]+o; t=t[dim(t)]; e=a[1][dim(a[1])]; hit=sum(np.abs(t-q).min()<=.05 if len(t) else False for q in e); false=sum(np.abs(e-q).min()>.05 for q in t); right=sum(max([m[q] for m in M] or [0])>=.9 for q in(0,1)); wrong=sum(max(m)<.9 for m in M)
        R.setdefault(nm,[]).append(dict(seed=s,right=right,wrong=wrong,bits=float(i["bits"]),cpu=float(i["cpu"]),f=[max([m[q] for m in M] or [0]) for q in(0,1)],one=i["stat"].get("became one",0),n=len(st.C),hit=int(hit),of=len(e),false=int(false)))
    print(s,{k:(v[-1]["right"],v[-1]["wrong"],f'{v[-1]["hit"]}/{v[-1]["of"]}+{v[-1]["false"]}',round(v[-1]["bits"]),round(v[-1]["cpu"],1)) for k,v in R.items()},flush=True)
json.dump(R,open(f"/tmp/c3_{ops}.json","w"))
for k,v in R.items(): print(f"{k:38} causes right {sum(z['right'] for z in v)}/{2*len(v)}, wrong {sum(z['wrong'] for z in v)}, scenes fully right {sum(z['right']==2 and z['wrong']==0 for z in v)}/{len(v)}, became one {sum(z['one'] for z in v)}, faded events seen {sum(z['hit'] for z in v)}/{sum(z['of'] for z in v)}, not there {sum(z['false'] for z in v)}, bits {np.mean([z['bits'] for z in v]):.0f}, cpu {np.mean([z['cpu'] for z in v]):.2f}")
