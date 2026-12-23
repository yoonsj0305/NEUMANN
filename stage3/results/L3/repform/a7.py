# every table of a6 is opened (inner law complete to 3 operations with the engine's difference layers); for each: signals computed from the shown terms, and whether the smallest law is right
import sys, json, os, time, random, math, collections
sys.path.insert(0,"."); import a6; X=a6.X
def sig(w):
    n=len(w); c=collections.Counter(w); bits=sum(v.bit_length() for v in w)/n
    dl=(sum(max(1,v.bit_length()) for v in c)+n*math.log2(len(c)) if len(c)>1 else max(1,w[0].bit_length()))/n
    d=[abs(b-a) for a,b in zip(w,w[1:])]; return round(bits,3),round(dl,3),round(sum(v.bit_length() for v in d)/len(d),3)
M=X.load("ABS"); It={i[0]:i for i in X.items("ABS")}; R=random.Random(7); by=collections.defaultdict(list)
for a in It: by[M[a]["class"]].append(a)
S=by["lags"]+by["longer"]+by["information"]+sorted(R.sample(by["range"],100))+sorted(R.sample(by["budget"],100))
part,parts=int(sys.argv[1]),int(sys.argv[2]); O=f"all_{part}.jsonl"; done={json.loads(l)[0] for l in open(O)} if os.path.exists(O) else set()
print(len(S),flush=True)
with open(O,"a") as h:
    for i,a in enumerate(S):
        if i%parts!=part or a in done: continue
        it=It[a]; off,sh,jd=it[1],it[2][:16],it[2][16:30]; t=time.time(); T=a6.tables(off,sh); out=[]
        for b,q,inv,st,w in T:
            z=a6.smallest(off+st,w,3,14); ok=None
            if z: p=None if z[3] is None else a6.unfold(off,sh,q,inv,z[3]); ok=p==list(jd)
            out.append([sig(w),0 if isinstance(q,(str,int)) else X.ops(q),inv,q,st,ok,z and z[0],z and z[1],z and z[2]])
        base=a6.smallest(off,list(sh),3,14)
        h.write(json.dumps([a,M[a]["class"],sig(sh),base and [base[0],base[3]==list(jd)],[o if o[5] is not None else o[:5] for o in out],round(time.time()-t,2)])+"\n"); h.flush()
