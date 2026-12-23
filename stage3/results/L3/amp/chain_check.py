import sys,json,collections,contextlib,io,re
sys.path.insert(0,"../repform"); import os; os.chdir("../repform")
import lineage_mod as LM
with contextlib.redirect_stdout(io.StringIO()): import c3
import b8; mid=json.load(open("mid.json")); D=json.load(open("replace.json")); C={a:r for a,r in json.load(open("cmp_SEP.json"))}
for b,n in (("0.15","3 s"),("1","20 s")):
    G=LM.dep(b); print("==",n,"dependent answers",len(G),collections.Counter(G.values()))
    k=sum(v>=2 for v in G.values())/len(G); print("   children of dependent answers / dependent answers = %.2f"%k)
    for name,ok in (("engine 80 s without knowledge",lambda a:D[a]["engine 80 s"][0]),("new tables without knowledge (10, evidence rule)",lambda a:bool(mid[a]["formed"][1])),("  same without the evidence rule",lambda a:any(x[1] for x in C[a]["signal"])),("wider language (8 own values)",lambda a:bool(mid[a]["flat"][1])),("known linear method",lambda a:bool(c3.known(a)))):
        print("   also solved by",name.ljust(50),{g:sum(1 for a in G if G[a]==g and ok(a)) for g in sorted(set(G.values()))},"of",len(G))
    left=[a for a in G if not D[a]["engine 80 s"][0] and not mid[a]["formed"][1] and not mid[a]["flat"][1]]; print("   only with knowledge (not by more time, new tables or wider language)",len(left),collections.Counter(G[a] for a in left),"| of these known method solves",sum(bool(c3.known(a)) for a in left)); print("    ",[(a,G[a]) for a in left])
