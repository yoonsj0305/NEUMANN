"""Independent recount of MID-1 D0 from its raw files. No engine is run. python3 recount.py <../mid1/runN>. Definitions: PLAN.md"""
import json,glob,sys,os,collections,statistics as st; from laws import *
D=sys.argv[1]; S="../results/L3/"; Q=json.load(open(S+"midq/cause.json")); E0={a:{r["id"]:r for r in json.load(open(S+f"ar59/lruns/eval_{a}.json"))["rows"]} for a in("FIX","STD","RES","RES_RETAIN")}
ALL=list(E0["RES"]); S81=[i for i in Q if i not in("c028","c228","c250")]; S70=[i for i in ALL if any(E0[a][i]["verdict"]=="VERIFIED" for a in E0)]; S46=[i for i in ALL if i not in Q and i not in S70]
def ex(i): return [(json.loads(e["input"]),(lambda y:y if isinstance(y,list) else [y])(json.loads(e["target"]))) for e in json.load(open(S+f"ar59/listfn/{i}.json"))["examples"][:32]]
EX={i:ex(i) for i in ALL}; T={i:tuple(map(tuple,(y for _,y in EX[i]))) for i in ALL}; dis=[]; R=collections.defaultdict(dict)
for f in sorted(glob.glob(D+"/*.jsonl")):
    name=os.path.basename(f).split(".")[0]
    for l in open(f):
        r=json.loads(l); a="X-" if r["arm"]=="X-" else "G" if name=="X" else name; i=r["id"]
        if r["law"]:
            r["f"]=P(r["law"]).frame(); g=[run(r["f"],x)==y for x,y in EX[i]]; r["fit"]=all(g[:16]); r["ok"]=all(g[16:])
            if not r["fit"] or (r["v"]==1)!=(r["ok"] and r["v"]>=0): dis.append((a,i,r["v"],r["fit"],r["ok"]))
        r["ans"]=r["v"] in(0,1); r["right"]=bool(r["ans"] and r.get("ok") and r.get("fit")); R[a][i]=r
def whole(d,B,ns):
    """W as the contract means it: laws of one program are met only together, so a program of several laws costs the product of their ranks"""
    o={}
    for i,r in d.items(): q=dict(r); late=r["ans"] and r["laws"]>1 and r["joint"]*ns*1e-9+r["cpu"]>B; q.update(right=r["right"] and not late,ans=r["ans"] and not late,cpu=B if late else r["cpu"]+(r["joint"]*ns*1e-9 if r["laws"]>1 and r["ans"] else 0)); o[i]=q
    return o
if "C" in R: R["W"]=whole(R["C"],5,4)
if "C80" in R: R["W80"]=whole(R["C80"],80,4)
ri=lambda a,I:{i for i in I if i in R[a] and R[a][i]["right"]}; wr=lambda a,I:{i for i in I if i in R[a] and R[a][i]["ans"] and not R[a][i]["right"]}; cp=lambda a,I:sum(R[a][i]["cpu"] for i in I if i in R[a])
print("A. every law run again on the original examples: laws",sum("f" in r for d in R.values() for r in d.values() if d is not R.get("W") and d is not R.get("W80")),"| disagreements with the program",len(dis),dis[:6])
print("sets",len(S81),len(S70),len(S46)); 
for a in("G","G80","W","W80","C","C80","N","X-","H","H80"):
    if a in R: print(f"  {a:4s} of 81: right {len(ri(a,S81)):3d} wrong {len(wr(a,S81)):2d} seen {sum(i in R[a] for i in S81):3d} cpu {cp(a,S81):6.0f} | of 70: right {len(ri(a,S70)):3d} wrong {len(wr(a,S70)):2d} | other 46: right {len(ri(a,S46)):3d} wrong {len(wr(a,S46)):2d}")
g=ri("G",S81); lost=wr("G",S70)
print("B. gate. D0-1 G right of 81:",len(g),"(>= 30)",len(g)>=30,"| D0-2 lost of the 70 when G goes first:",len(lost),"(<= 2)",len(lost)<=2,sorted(lost))
if "W80" in R:
    d=len(g)-len(ri("W80",S81)); print("   D0-3 G - W16:",d,"(> 0)",d>0,"| if a joint test costs 1 / 4 / 16 ns, W16 =",[sum(whole(R["C80"],80,k)[i]["right"] for i in S81 if i in R["C80"]) for k in(1,4,16)],"| with the cut given for free (C80)",len(ri("C80",S81)))
scan=lambda i:[s for e in parts(R["G"][i]["f"]) for s in subs(e) if s[0]=="s"]
print("C. formation"); F={i for i in g if scan(i)}; nN=F-ri("N",S81); nX=F-ri("X-",S81); both=F&(ri("N",S81)|ri("X-",S81))
print("   right answers of G",len(g),"with a formed column",len(F),"| not solved when no column may read its own previous row (N)",len(nN),"| not solved when only the used columns are forbidden (X-)",len(nX),"| formed is needed (not solved by N): %.0f%%"%(100*len(nN)/max(1,len(F))))
for a in("W","W80","C","C80","H","G80","H80"):
    if a in R: o=ri(a,S81); print(f"   G only against {a}: {len(g-o)}  {a} only: {len(o-g)}  both {len(g&o)}")
if "G80" in R and "W80" in R: print("   same 80 s: G80",len(ri("G80",S81)),"W80",len(ri("W80",S81)),"C80",len(ri("C80",S81)),"H80",len(ri("H80",S81)) if "H80" in R else "-")
print("D. preservation"); Er=lambda i:E0["RES"][i]["verdict"]=="VERIFIED"; ch=[i for i in ALL if (R["G"][i]["right"] if R["G"][i]["ans"] else Er(i))]; e=[i for i in ALL if Er(i)]; cg=cp("G",ALL); ce=sum(E0["RES"][i]["cpu"] for i in ALL); cc=cg+sum(E0["RES"][i]["cpu"] for i in ALL if not R["G"][i]["ans"])
print("   E alone right",len(e),"wrong",sum(E0["RES"][i]["verdict"]=="WRONG" for i in ALL),"cpu %.0f (Python)"%ce,"| G first, then E: right",len(ch),"cpu %.0f"%cc,"| right in E and lost",len(set(e)-set(ch)),"| wrong of G on the 200",len(wr("G",ALL)),"of H",len(wr("H",ALL)) if "H" in R else "-")
print("E. computation (compiled arms only)")
for a in("W","W80","C","C80","H","H80","G80"):
    if a in R:
        b=sorted(g&ri(a,S81)); 
        if b: print(f"   solved by both G and {a}: {len(b)} tasks, cpu G {cp('G',b):.1f} {a} {cp(a,b):.1f} = {cp(a,b)/cp('G',b):.2f} times, median ratio {st.median(R[a][i]['cpu']/R['G'][i]['cpu'] for i in b):.2f} | cpu per right answer of the 81: G {cp('G',S81)/len(g):.1f} {a} {cp(a,S81)/max(1,len(ri(a,S81))):.1f}")
for f in sorted(glob.glob(D+"/oldfold.*.txt")): print("   old language compiled:",open(f).read().strip().split("\n")[-1][:200])
print("F. what the cycle would need"); U=set(S81)
for a in("G","G80","W80","C80","H","H80"):
    if a in R: U-=ri(a,S81)
U0=set(S81)
for a in("G","G80","W80","C80"):
    if a in R: U0-=ri(a,S81)
print("   2. enough information, solved by nothing at 80 s:",len(U),"of 81 = %.0f%%"%(100*len(U)/81),"| without the arm that is handed columns by a person:",len(U0)); print("     ",*sorted(U))
K=collections.defaultdict(set); per={i:{skel(e) for e in parts(R["G"][i]["f"]) if ops(e)>=3} for i in g}
for i in per:
    for k in per[i]: K[k].add(T[i])
back={i for i in per if any(len(K[k])>1 for k in per[i])}; easy=back&ri("C",S81) if "C" in R else set()
print("   3. relations that come back (law with 3 or more operations, constants left open, in tasks with different answers): different relations",len(K),"in 2 or more tasks",sum(len(v)>1 for v in K.values()),"| tasks holding one",len(back),"| of these not reached by plain enumeration in 5 s (C)",len(back-easy),"(>= 8)",len(back-easy)>=8)
for k,v in sorted(K.items(),key=lambda z:-len(z[1]))[:6]: print("      ",len(v),k)
C=collections.Counter(s for i in g for s in {skel(s) for s in scan(i)}); print("      formed columns, constants left open:",len(C),"different,",sum(v>1 for v in C.values()),"in 2 or more tasks;",C.most_common(6))
print("   4. everything G spent on the 81: %.0f CPU s = the most any learning could save there, its own cost included"%cp("G",S81))
json.dump(dict(unsolved=sorted(U),unsolved_no_person=sorted(U0),needs=sorted(nN),lost=sorted(lost)),open(os.path.basename(D.rstrip("/"))+".json","w"))
