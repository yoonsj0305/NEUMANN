"""Real records, development ones only (the sealed sixty stay closed): what the loop adds, and what it breaks."""
import sys,json,warnings; warnings.filterwarnings("ignore"); sys.path[:0]=["/home/claude/neumann/stage3/whole"]; from whole import *; sys.path.append(HW+"/../joint"); from eye import by_eye,Plain
import beats as B; P_=by_eye(Plain()); T=Tongue("own"); R={}
for rec in("a03","a05","a17","a19","a25","a01","a11","a14","a15","a27","a38","a39","a50","a62"):
    raw=B.signal(rec); X=B.together(raw,40*B.FS)[:,:40*B.FS]; Sc=B.Beats(X); b=B.beats(rec); b=b[b<40]; m=[B.classic(raw,i)[0] for i in(False,True)]; m=[q[q<40] for q in m]
    for nm,k,h in(("eye alone",dict(T=None),0),("both ways",dict(T=T),0),("eye with people's word",dict(T=None),1),("both ways with people's word",dict(T=T),1)):
        one.HUMAN=bool(h); st,i=whole(Sc,P_,1.,**k); f=lambda c,e:max(float(B.match(Sc.t[c.kind>=0]+o+g,e)) for o in(-.06,-.04,-.02,0,.02,.04,.06) for g in [0.]+[s*q[0]/B.FS for q in c.parts for s in(1,-1)]); M=[(f(c,b),max(f(c,e) for e in m)) for c in st.C]; big=[max(z) for c,z in zip(st.C,M) if c.n>=20]
        R.setdefault(nm,[]).append(dict(rec=rec,child=max([z[0] for z in M] or [0]),mother=max([z[1] for z in M] or [0]),wrong=sum(z<.8 for z in big),bits=float(total(st)),cpu=float(i["cpu"]),one=i["stat"].get("became one",0),laws=i["stat"].get("laws",0)))
    print(rec,{k:(round(v[-1]["child"],2),round(v[-1]["mother"],2),v[-1]["wrong"],round(v[-1]["bits"]),round(v[-1]["cpu"],1)) for k,v in R.items()},flush=True)
json.dump(R,open("/tmp/e1.json","w"))
for k,v in R.items(): print(f"{k:30} hidden heart {sum(z['child']>=.8 for z in v)}/{len(v)}, mother {sum(z['mother']>=.8 for z in v)}, wrong causes (20 or more events) {sum(z['wrong'] for z in v)}, bits {np.mean([z['bits'] for z in v]):.0f}, cpu {np.mean([z['cpu'] for z in v]):.2f}, became one {sum(z['one'] for z in v)}")
