"""Recount of FAILEV without any code of the test (written before any result was read). Counts, the criteria of section 6 and the ledger of section 7 from the raw files.   python3 recount.py <learn dir> <final.json>"""
import json,sys,glob,random,statistics as st
d,fin=sys.argv[1:3]; H="H1 H2 H3 H4 H5".split(); LL="L1 L2 L4 L5 L6".split(); A=H+LL; nxt={}
for g in (H,LL):
    for a,b in zip(g,g[1:]+g[:1]): nxt[a]=b
J=lambda n: json.load(open(f"{d}/{n}.json")); K=json.load(open(__file__.rsplit("/",4)[0]+"/results/L3/phaseB/ar58/calibration.json"))["k_cpu_per_application"] if "/" in __file__ else None
truth={w:{i:p["judged"] for i,p in J(f"{w}_truth")["problems"].items()} for w in A}; share={}; wrong={}; cnt={}
def ev(w,rows): ok=[r["p"]==truth[w][r["id"]] for r in rows]; no=[r["p"] is not None and not o for r,o in zip(rows,ok)]; assert len(rows)==120 and len({r["id"] for r in rows})==120; return sum(ok),sum(no)
for arm in ("S","F","X","Splus","Flist","Long"):
    for w in (LL if arm=="Splus" else A): cnt[arm,w],wrong[arm,w]=ev(w,J(f"{w}_use_{arm}")["eval"])
def ci(v,n=10000,seed=20261223):
    r=random.Random(seed); z=sorted(st.fmean(r.choice(v) for _ in v) for _ in range(n)); return round(z[n*25//1000],2),round(z[n*975//1000-1],2)
diff=lambda a,b,W:[(cnt[a,w]-cnt[b,w])/1.2 for w in W]; o={}
for n,a,b,W in (("F-S","F","S",A),("F-S H","F","S",H),("F-S L","F","S",LL),("F-X","F","X",A),("F-S+ L","F","Splus",LL)): v=diff(a,b,W); o[n]={"mean":round(st.fmean(v),3),"interval":ci(v),"positive":sum(x>0 for x in v),"per world":[round(x,1) for x in v]}
K1=o["F-S"]["mean"]>=4 and o["F-S"]["interval"][0]>0 and o["F-S"]["positive"]>=8 and o["F-S L"]["mean"]>0 and o["F-S L"]["positive"]>=4; K2=o["F-X"]["interval"][0]>0; K3=o["F-S+ L"]["interval"][0]>0 and o["F-S+ L"]["positive"]>=4
res={w:[json.loads(l) for l in open(f"{d}/{w}_resolve_{w}.jsonl")] for w in A}; un={w:{o_["id"] for o_ in J(f"{w}_start")["unanswered"]} for w in A}; assert all({r["id"] for r in res[w]}==un[w] for w in A)
s1={w:sum(r["best"] is not None for r in res[w]) for w in A}; right={w:sum(r["best"] is not None and r["best"]["p"]==truth[w][r["id"]] for r in res[w]) for w in A}
use=lambda rows:sum(r["a"] for r in rows)*K; learn=sum(sum(r["a"] for r in J(f"{w}_start")["rows"]) for w in A)*K; gen=sum(r["work"] for w in A for r in res[w])*K+sum(J(f"{w}_use_F")["form_cpu"] for w in A)
nF=sum(cnt["F",w] for w in A); AF=learn+gen+sum(use(J(f"{w}_use_F")["eval"]) for w in A); nS={1:sum(cnt["S",w] for w in A)}; AS={1:learn+sum(use(J(f"{w}_use_S")["eval"]) for w in A)}
for f in (2,4,8,16): nS[f]=sum(ev(w,J(f"{w}_deep")[str(f)])[0] for w in A); AS[f]=learn+sum(use(J(f"{w}_deep")[str(f)]) for w in A)
ans="no" if any(nS[f]>=nF and AS[f]<=AF for f in nS) else "yes" if max(AS.values())>=AF else "undecided"
print(json.dumps({"solved of 1200 (S+ of 600)":{a:sum(cnt[a,w] for w in (LL if a=="Splus" else A)) for a in ("S","F","X","Splus","Flist","Long")},"solved H / L":{a:[sum(cnt.get((a,w),0) for w in H),sum(cnt[a,w] for w in LL)] for a in ("S","F","X","Splus","Flist","Long")},"wrong":{a:sum(wrong[a,w] for w in (LL if a=="Splus" else A)) for a in ("S","F","X","Splus","Flist","Long")},"re-solutions kept":s1,"right among them":right,**o,"K1":K1,"K2":K2,"K3":K3,"survives":K1 and K2 and K3,"F total s":AF,"S solved by budget":nS,"S total s by budget":AS,"computation":ans},indent=1))
f=json.load(open(fin)); v=f["verdict"]; t=f["total computation"]; same=[v["K1"]==K1,v["K2"]==K2,v["K3"]==K3,abs(v["F-S"][0]-o["F-S"]["mean"])<.01,abs(v["F-X"][0]-o["F-X"]["mean"])<.01,abs(v["F-S+ on L"][0]-o["F-S+ L"]["mean"])<.01,t["F solved"]==nF,abs(t["F total s"]-AF)<1,{int(k):x for k,x in t["S solved by budget"].items()}==nS,all(abs(t["S total s by budget"][str(k)]-x)<1 for k,x in AS.items()),t["answer"]==ans,f["stage 1"]==s1]
print("equal to the frozen scorer:",sum(same),"of",len(same))
