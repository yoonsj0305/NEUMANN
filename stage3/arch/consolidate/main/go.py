"""The single run.  python3 go.py <out folder> <full hash of the frozen commit> <CPU s already spent on tests>
Stage 1, meter check on used worlds; if any point is missed the program ends and no sealed seed is ever expanded. Stage 2, seeds <hash>:1, :2 ... until 12 worlds are done."""
import sys,os,json,subprocess,resource
H=os.path.dirname(os.path.abspath(__file__)); S=H+"/../../.."; D,HASH,SPENT=os.path.abspath(sys.argv[1]),sys.argv[2],float(sys.argv[3]); assert len(HASH)==40; os.makedirs(D); STOP=7000
def spent():
    a=resource.getrusage(resource.RUSAGE_CHILDREN); b=resource.getrusage(resource.RUSAGE_SELF); return SPENT+a.ru_utime+a.ru_stime+b.ru_utime+b.ru_stime
def arm(seed,a,f,cycles=20):
    e=dict(os.environ,PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1"); p=subprocess.run([sys.executable,H+"/run.py",seed,a,f,str(STOP-spent()),str(cycles)],env=e,capture_output=True,text=True)
    r=json.load(open(f)) if os.path.exists(f) else {}; print(os.path.basename(f),r.get("why","stopped"),"code",p.returncode,p.stderr.strip()[-200:],"| CPU",round(r.get("cpu",0),1),"work",round(r.get("work",0),1),"| spent",round(spent()),flush=True); return r if p.returncode==0 and r.get("why") not in(None,"limit") else None
res={}; miss=[]
for w in(1,2,5,4):
    b=json.load(open(f"{S}/results/LOOP2/B_int_latent_w{w}.json")); n=3 if w==4 else 20
    for a in("KL" if w%2 else "LK"):
        r=arm(b["seed"],a,f"{D}/check_{a}_w{w}.json",n)
        if r is None: sys.exit("METER CHECK: a run did not finish -> stop")
        d=json.load(open(f"{H}/../dev/run/{a}_w{w}.json")); hs=d["hist"][:n]; k=len(hs); want={i:v["prog"] for i,v in d["solved"].items() if v["cycle"]<k}; res[a,w]=r
        if {i:v["prog"] for i,v in r["solved"].items()}!=want or [h["nodes"] for h in r["hist"]]!=[h["nodes"] for h in hs]: miss.append(f"1 differs from the record: {a} world {w}")
        if a=="K" and [h["nodes"] for h in r["hist"]]!=[h["nodes"] for h in b["hist"][:k]]: miss.append(f"1 differs from stored B: world {w}")
q={k:r["work"]/r["cpu"] for k,r in res.items()}; print("work / CPU",{f"{a}{w}":round(v,3) for (a,w),v in q.items()},"largest over smallest %.2f"%(max(q.values())/min(q.values())))
if max(q.values())/min(q.values())>1.5: miss.append("2 work and CPU drift apart by more than 1.5")
for w in(1,2,5,4):
    c,m=res["L",w]["cpu"]/res["K",w]["cpu"],res["L",w]["work"]/res["K",w]["work"]; print("world",w,"L/K by CPU %.2f, by work %.2f"%(c,m))
    if abs(c-m)>.1: miss.append(f"3 world {w}: the two L/K differ by {abs(c-m):.2f}")
json.dump(dict(miss=miss,ratio={f"{a}{w}":v for (a,w),v in q.items()},spent=spent()),open(D+"/check.json","w"))
if miss: sys.exit("METER CHECK missed -> stop, no sealed seed expanded: "+"; ".join(miss))
print("METER CHECK passed, spent",round(spent()),flush=True); done=0; w=0
while done<12:
    w+=1
    if spent()>STOP: print("limit, worlds done",done); break
    o="KL" if w%2 else "LK"; r1=arm(f"{HASH}:{w}",o[0],f"{D}/{o[0]}_w{w}.json")
    if r1 is None and not os.path.exists(f"{D}/{o[0]}_w{w}.json") and spent()<STOP: print("the generator gives no world for number",w,"-> next number",flush=True); continue
    r2=arm(f"{HASH}:{w}",o[1],f"{D}/{o[1]}_w{w}.json") if r1 else None
    if not(r1 and r2): print("limit inside world",w,"worlds done",done); break
    done+=1
print("END worlds",done,"spent",round(spent()))
