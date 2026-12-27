"""G0. With no problem that may be asked, the program is the base alone: answers and node counts must equal the stored records.  python3 g0.py <out> <CPU cap s>"""
import sys,os,json,time,resource
H=os.path.dirname(os.path.abspath(__file__)); S_=H+"/../../.."; sys.path[:0]=[S_,H]; import loop2 as G
def inquire(seed,dom,askable):
    G.set_domain(dom); r=G.run_condition("B",seed,"latent",log=lambda *a:0)          # static first, always
    if askable: raise SystemExit("asking is G2, not approved")
    return r
D,CAP=sys.argv[1],float(sys.argv[2]); resource.setrlimit(resource.RLIMIT_CPU,(int(CAP),int(CAP)+5)); ok=[]
for dom,w in[("list",w) for w in range(1,6)]+[("int",w) for w in(1,2,5,3,4)]:
    b=json.load(open(f"{S_}/results/LOOP2/B_{dom}_latent_w{w}.json")); r=inquire(b["seed"],dom,()); same={str(k):v["prog"] for k,v in r["solved"].items()}=={k:v["prog"] for k,v in b["solved"].items()} and [h["nodes"] for h in r["hist"]]==[h["nodes"] for h in b["hist"]]; ok.append(same); print(dom,w,"same as the record:",same,"CPU",round(time.process_time()),flush=True)
print("G0:","넘음" if len(ok)==10 and all(ok) else "미달")
