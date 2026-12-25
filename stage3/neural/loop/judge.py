"""Reads the hidden laws and the last inputs, after every run is written.  python3 judge.py <folder>"""
import sys,os,json,glob,collections
from loop import *; sys.path.insert(0,S_+"/arch/discovery"); from window import worlds,callers
D=sys.argv[1]; R={}
for f in glob.glob(D+"/*_w?.json"): r=json.load(open(f)); R.setdefault(r["arm"],{})[r["world"]]=r
Z=list(worlds()); WW={w:(C,hid,seed,hs,posed,sb,so) for n,w,C,hid,seed,hs,posed,sb,so in Z if n=="LOOP-2 list"}; G.set_domain("list"); out={}; r=random.Random("judge"); LONG=[tuple(r.randrange(4) for _ in range(r.randint(10,20))) for _ in range(200)]
SH={(w,i):[h for h in hs if i in callers(C,posed,h)] for w,(C,hid,seed,hs,posed,sb,so) in WW.items() for i in posed}
for a in sorted(R):
    new=[];lost=wrong=far=0;cpu=0;pairs=collections.Counter(); law=[]
    for w,x in sorted(R[a].items()):
        C,hid,seed,hs,posed,sb,so=WW[w]; inv=[TREE(p) for p in x["inv"]]; cpu+=x["stat"]["cpu"]; st=[posed.index(i) for i in sb]; assert sorted(st)==x["start"]
        for i,p in x["solved"].items():
            i=int(i); c=posed[i]; ok=all(G.safe(TREE(p),q,inv)==y for q,y in G.make_task(C[c][2],hid,f"{seed}:{c}")["final"]); lg=[(G.safe(C[c][2],q,hid),G.safe(TREE(p),q,inv)) for q in LONG]; far+=any(u!=v for u,v in lg if u is not None)
            if i in st: lost+=not ok
            else: wrong+=not ok; new+=[(w,c)]*ok
        lost+=sum(str(i) not in x["solved"] for i in st)
        for f in x["found"]:
            if f.get("members"): m=[posed[k] for k in f["members"]]; pairs["one law shared by all members" if any(all(h in SH[w,k] for k in m) for h in hs) else "a law shared by some" if any(sum(h in SH[w,k] for k in m)>1 for h in hs) else "no shared law"]+=1
            if f.get("middle"):
                g=TREE(f["middle"]); q=[(G.safe(g,z,inv)) for z in LONG[:60]]; law.append(any(q==[G.safe(("I",h,"x"),z,hid) for z in LONG[:60]] for h in hs))
    out[a]=dict(right=41+len(new)-lost if len(R[a])==5 else None,new=len(new),by=[sum(z==w for z,_ in new) for w in range(1,6)],lost=lost,wrong=wrong,differs_on_long=far,how=dict(collections.Counter(f["how"] for x in R[a].values() for f in x["found"])),groups=dict(pairs),middle_is_a_hidden_law=sum(law),cpu=round(cpu),new_ids=new); o=out[a]; print(f"{a:6s} worlds {len(R[a])} right {o['right']} new {o['new']} {o['by']} | lost {lost} wrong {wrong} differs on longer lists {far} | {o['how']} | opened through groups: {o['groups']}, the middle is itself a hidden law {sum(law)} | CPU {o['cpu']}")
json.dump(out,open(D+"/judged.json","w"),default=int)
allnew={z:[a for a in out if z in out[a]["new_ids"]] for a in out for z in out[a]["new_ids"]}
for z in sorted(allnew): print("  world",z[0],"concept",z[1],"laws given would open it:",z[1] in WW[z[0]][6],"| by",allnew[z])
