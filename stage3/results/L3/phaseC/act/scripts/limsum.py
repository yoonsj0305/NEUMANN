import json, sys
sys.path.insert(0,"/home/claude/neumann/stage3")
import l3pc_sep_judge as J
truth,data=J.load(True)
S=("REL","REV","UNREL","REL59","HID59","UNREL59"); D="/home/claude/neumann/stage3/results/L3/phaseC/act/"
L={s:json.load(open(D+f"limits_{s}.json")) for s in S}; N={s:json.load(open(D+f"need_{s}.json")) for s in S}
R={(s,r["arm"],r["factor"]):r for s in S for r in data[s]["runs"]}
def sc(get):
    v=w=a=0; vs=set(); ws=set()
    for s in S:
        for t in get(s):
            x=J.verdict(t["p"],truth[s][t["id"]],t.get("unk")); a+=t["a"]
            if x==J.V: vs.add((s,t["id"]))
            if x==J.W: ws.add((s,t["id"]))
    return vs,ws,a
print("solved/wrong/work(G) by budget 1 3 10 20 80 s")
base={}
for n in ("C-4","C-5S","RESET-5"):
    row=[]
    for f in (0.05,0.15,0.5,1,4):
        v,w,a=sc(lambda s:R[s,n,f]["tasks"]); base[n,f]=(v,w); row.append(f"{len(v)}/{len(w)}/{a/1e9:.2f}")
    print("%-12s"%n,row)
for n in ("W30",):
    print("%-12s"%"no limit",[ (lambda q:f"{len(q[0])}/{len(q[1])}/{q[2]/1e9:.2f}")(sc(lambda s:N[s][f"{n} x{f:g}"])) for f in (0.05,0.15,0.5,1,4)])
for n in ("ops<=2","ops<=3","ops<=4","margin 0","margin 5","margin 10"):
    row=[]; ex=[]
    for f in (0.05,0.15,0.5,1,4):
        v,w,a=sc(lambda s:L[s][f"{n} x{f:g}"]); row.append(f"{len(v)}/{len(w)}/{a/1e9:.2f}")
        ex.append((f,"lost",len(base['C-5S',f][0]-v),"gained",len(v-base['C-5S',f][0]),"new wrong",len(w-base['C-5S',f][1])))
    print("%-12s"%n,row); print("             vs C-5S",ex)
