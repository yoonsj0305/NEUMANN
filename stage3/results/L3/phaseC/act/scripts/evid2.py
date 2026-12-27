import json, collections, math, sys, re
sys.path.insert(0,"/home/claude/neumann/stage3")
import l3pc_sep_judge as J
truth,data=J.load(True)
S=("REL","REV","UNREL","REL59","HID59","UNREL59")
E={s:json.load(open(f"/home/claude/neumann/stage3/results/L3/phaseC/act/evidence_{s}.json")) for s in S}
def hyp(i):
    if i["own"]: return i["hyp"]+1
    sz=i["sizes"]; N=lambda l: sum(sz[:max(0,l)+1]) if l>=0 else 0
    b=i["lv"]
    if b==0: return i["nz"]
    return max(1,i["nz"])*(4*N(b-1)+67*4*N(b-2)+ (6500 if b>=2 else 68))
m2=lambda i: i["null2"]-math.log2(hyp(i))
for f in ("x0.05","x0.5","x1","x4"):
    rows=[]; ver={}
    for s in S:
        for r in E[s][f]:
            ver[s,r["id"]]=J.verdict(r["p"],truth[s][r["id"]])
            if r["s"] and r.get("info"): rows.append((m2(r["info"]),ver[s,r["id"]],r["info"]["own"],s,r["id"],r["s"],r["info"]))
    R=[x for x in rows if x[1]==J.V]; W=[x for x in rows if x[1]==J.W]
    roots=collections.Counter()
    def bad(x):
        used=re.findall(r"z=[LFX](A\d+)",x[5]); return [u for u in used if ver[x[3],u]!=J.V]
    for x in W: roots["no knowledge" if not re.search("z=",x[5]) else "knowledge from a wrong answer" if bad(x) else "knowledge from right answers"]+=1
    rr=collections.Counter("no knowledge" if not re.search("z=",x[5]) else "knowledge from a wrong answer" if bad(x) else "knowledge from right answers" for x in R)
    print(f,"right",len(R),dict(rr),"| wrong",len(W),dict(roots))
    for th in (-20,-10,-5,0,5,10,15,20,30): print(f"   margin2 >= {th:3d}: right {sum(x[0]>=th for x in R):3d} wrong {sum(x[0]>=th for x in W):3d}  (of these from right knowledge or none: {sum(x[0]>=th and not bad(x) for x in W)})")
    if f=="x1":
        for x in sorted(W): print("   W %6.1f null2 %.0f hyp 2^%.1f"%(x[0],x[6]["null2"],math.log2(hyp(x[6]))),x[3:6],"FROM WRONG" if bad(x) else "")
        for x in sorted(R)[:25]: print("   R %6.1f null2 %.0f hyp 2^%.1f"%(x[0],x[6]["null2"],math.log2(hyp(x[6]))),x[3:6])
