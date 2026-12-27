"""New questions put to structures already found. A: three of the four electrodes are taken away on the unseen stretch: where are the beats of each heart? The found causes are not learned again. B: the sentence `as lately`, learned nowhere in this scene, tested on beats marked by others, not on beats we chose ourselves. C: when is the next one?"""
import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint/tried"); from s3 import *; from eye import Plain; from principle import *; import pickle
H_=pickle.load(open(sys.argv[1],"rb")); sd={}; tot={k:[] for k in("found before","anew","classic")}; cost={k:0. for k in tot}; law=[]; err=[]
for rec,(r,C,_,_) in H_.items():
    for c in C:
        R=waits(np.arange(len(c.kind))/FS,c.kind,1)[0]
        if len(R)>10 and c.drift is not None: sd.setdefault(rec,[]).append(1.48*np.median(np.abs(R[:,0]-R[:,2])))
for rec,(r,C,_,_) in H_.items():
    x=signal(rec); b=beats(rec); u=b[b>=40]-40; k=int(np.argmax([z["child_full"] for z in r["causes"]])); found=r["causes"][k]["child_full"]>=.8; o={q:[] for q in tot}
    for e in range(4):
        y=x[e:e+1,CUT:]; B=Beats(y); T=time.process_time(); Q=[c.copy() for c in C]; [setattr(c,"make",c.make[e:e+1]) for c in Q]; D,_=says(B,Q,go_on=True); o["found before"].append(float(match(full(B,D[k]),u))); cost["found before"]+=time.process_time()-T
        T=time.process_time(); s,S=stories(B,by_eye(Plain()),.6,2,same,most=6); o["anew"].append(max([float(match(full(B,c),u)) for c in s.C] or [0.])); cost["anew"]+=time.process_time()-T
        T=time.process_time(); z=np.repeat(y,4,0)
        try: o["classic"].append(float(match(classic(z.astype(float))[1],u)))
        except Exception: o["classic"].append(0.)
        cost["classic"]+=time.process_time()-T
    [tot[q].append((found,v)) for q,v in o.items()]
    w=np.log(np.diff(b)); ob=np.array([(w[i],w[i-1],np.median(w[i-5:i]),w[i-2]) for i in range(5,len(w))]); t=b[6:]; A_,U=ob[t<40],ob[t>=40]; oth=float(np.median([v for q,l in sd.items() if q!=rec for v in l])); f=lambda y,m,s:float(bits(y,m,max(s,.015)).mean()); none=float(bits_none(U[:,0],np.exp(A_[:,0]).mean()).mean()); fb,fs=fit(A_,()); law.append((f(U[:,0],U[:,2],oth)-none,f(U[:,0],fb[0],fs)-none))
    if found:
        c=C[k]; err.append((np.median(np.abs(np.exp(U[:,2])-np.exp(U[:,0])))*1000,np.median(np.abs(np.exp(fb[0])-np.exp(U[:,0])))*1000,np.median(np.abs(np.exp(U[:,1])-np.exp(U[:,0])))*1000))
    print(rec,"found",found,{q:np.round(v,2).tolist() for q,v in o.items()},"law bits a beat, as lately / own usual",np.round(law[-1],2),flush=True)
for q,v in tot.items(): g=[z for f,z in v if f]; print(q,"one electrode, records where the heart was found:",len(g),"mean F1",round(float(np.mean(g)),3),">=.8",sum(a>=.8 for z in g for a in z),"of",4*len(g),"| all records mean",round(float(np.mean([z for _,z in v])),3),"cpu",round(cost[q],1))
print("on beats marked by others: `as lately` without learning",round(np.mean([a for a,_ in law]),2),"own usual",round(np.mean([b for _,b in law]),2),"lately better in",sum(a>b for a,b in law),"of",len(law)); print("next beat, ms error: lately, usual, last",np.round(np.mean(err,0),1))
