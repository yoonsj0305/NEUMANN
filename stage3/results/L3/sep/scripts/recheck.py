"""independent recount of the main numbers from the raw runs (no code shared with the judge)"""
import json, glob, collections
D="/home/claude/neumann/stage3/results/L3/sep/"
truth={}
for st,v in json.load(open(D+"sep_truth.json")).items():
    for o in v: truth[st,o["id"]]=o["judged"]
S=collections.defaultdict(set); W=collections.defaultdict(set); A=collections.defaultdict(dict); miss5=missS=pairs=0; same=collections.Counter(); per=collections.Counter()
for f in sorted(glob.glob(D+"runs/*.json")):
    d=json.load(open(f)); st=d["stream"]
    for r in d["runs"]:
        k=(r["arm"],r["factor"])
        for t in r["tasks"]:
            i=(st,t["id"]); A[k][i]=t["a"]
            if t["p"] is not None: (S if t["p"]==truth[i] else W)[k].add(i)
        if r["arm"]=="C-4":
            for t,p in zip(r["tasks"],r["probes"]):
                x,y=p["C-4"],p["C-5"]; i=(st,t["id"])
                if x["F0"]:
                    pairs+=1; miss5+=any(h not in y["F0"] for h in x["F0"]); missS+=any(h not in y["E"] for h in x["F0"])
                if r["factor"] in (1,4):
                    same["pairs"]+=1; same["lost"]+=x["p"]==truth[i]!=y["p"]; same["new wrong"]+=(y["p"] not in (None,truth[i])) and (x["p"] in (None,truth[i]))
                    same["larger"]+=x["z"] is not None and y["z"] is not None and y["z"]>x["z"]
for f in (0.05,0.15,0.5,1,4):
    print(f,{a:(len(S[a,f]),len(W[a,f]),round(sum(A[a,f].values())/1e9,2)) for a in ("C-4","C-5","C-4S","C-5S","RESET-4","RESET-5")})
for a in ("C-5","C-4S","C-5S"):
    for f in (1,4): print(a,f,"lost",sorted(S["C-4",f]-S[a,f]),"new wrong",sorted(W[a,f]-W["C-4",f]),"gained",len(S[a,f]-S["C-4",f]))
print("same state",dict(same),"tables: pairs",pairs,"missing C-5",miss5,"C-5S",missS)
for g in ["LINK%d"%i for i in range(1,6)]+["NAT%d"%i for i in range(1,6)]:
    b=[i for i in S["C-4",1]&S["C-5S",1] if i[0]==g]; al=[i for i in A["C-4",1] if i[0]==g]
    print(g,len(b),round(sum(A["C-5S",1][i] for i in b)/sum(A["C-4",1][i] for i in b),4),round(sum(A["C-5S",1][i] for i in al)/sum(A["C-4",1][i] for i in al),4))
lost=S["C-4",1]-S["C-5S",1]; print("C-5S losses solved with the knowledge emptied:",len(lost&S["RESET-5",1]),"of",len(lost), "| by C-5:",len(lost&S["C-5",1]))
for f in (0.05,0.15,0.5,1,4):
    for a,z in (("C-4","RESET-4"),("C-5","RESET-5"),("C-5S","RESET-5")): print(f,a,"+%d/-%d"%(len(S[a,f]-S[z,f]),len(S[z,f]-S[a,f])),end="  ")
    print()
both=S["C-4",1]&S["C-5",1]; print("C-5 / C-4 work on tasks solved by both",round(sum(A["C-5",1][i] for i in both)/sum(A["C-4",1][i] for i in both),4))
both=S["C-4",1]&S["C-5S",1]; print("C-5S / C-4 work on tasks solved by both",round(sum(A["C-5S",1][i] for i in both)/sum(A["C-4",1][i] for i in both),4))
