"""Counting only, from run/ and the stored definitions; nothing is searched."""
import json,sys,os,collections,statistics as st; HS=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HS+"/../neural/deep"]
from engine import *; import worlds as WO; WO.F=lambda n:f"{HS}/worlds/{n}.json"; D={};S={}; t=collections.Counter(); late=[]; same=0; U=collections.Counter(); LEN=collections.defaultdict(list); early=[]
for k in range(1,11):
    w=f"s{k}"; d,s=[json.load(open(f"{HS}/run/{a}_{w}.json")) for a in "DS"]; assert d["cpu"]>=24.9 and s["cpu"]>=24.9; q=[{int(n) for n,v in r["solved"].items() if v["right"]} for r in(d,s)]; nd=set(d["need"]); assert nd==set(s["need"]); a,b=len(q[0]&nd),len(q[1]&nd); t["D need"]+=a; t["S need"]+=b; t["win"]+=b>a; t["lose"]+=b<a; t["D other"]+=len(q[0]-nd); t["S other"]+=len(q[1]-nd); t["D wrong"]+=sum(not v["right"] for v in d["solved"].values()); t["S wrong"]+=sum(not v["right"] for v in s["solved"].values()); t["only D"]+=len(q[0]-q[1]); t["only S"]+=len(q[1]-q[0]); t["needing"]+=len(nd); t["D states"]+=d["stat"]["states"]; t["S states"]+=s["stat"]["states"]; t["price s"]+=s["price"]["cpu"]; t["D made"]+=len(d["made"]); t["S made"]+=len(s["made"])
    T=[(d["solved"][str(n)]["at"],s["solved"][str(n)]["at"]) for n in q[0]&q[1]&nd]; late+=T; early+=[v["at"] for r in(d,) for n,v in r["solved"].items() if v["right"]]
    wd,M,C,hid=WO.build(w); po=[c for c in C if c[1]]; F=lambda p:"x" if p=="x" else (sub_(F(hid[p[1]]),F(p[2])) if p[0]=="I" else (p[0],)+tuple(F(c) for c in p[1:]))
    def sub_(q,z): return z if q=="x" else (q[0],)+tuple(sub_(c,z) for c in q[1:])
    def nm(p,a): return a if p=="x" else ([a.append(p[0])] and None) or [nm(c,a) for c in p[1:]] and a
    ops={h for h,m in M.items() for _ in [0] if any(True for _ in [0])}; done=q[0]|q[1]
    for n in nd-done:
        c=nm(F(po[n][2]),[]); u=[z for z in c if z in M]; U["one hidden call" if len(u)==1 else "one operation, several calls" if len(set(u))==1 else "two or more hidden operations"]+=1; LEN["left"].append(len(c))
    for n in nd&done: LEN["solved"].append(len(nm(F(po[n][2]),[]))); 
print(dict(t)); print("solved by both: seconds D, S",sorted(late),"| S earlier",sum(b<a-.2 for a,b in late),"later",sum(b>a+.2 for a,b in late)); print("D: right answers found in the first 5 s",sum(a<=5 for a in early),"5-15 s",sum(5<a<=15 for a in early),"15-25 s",sum(a>15 for a in early)); print("unsolved and needing",dict(U),"| written out, words: solved median",st.median(LEN["solved"]),"left median",st.median(LEN["left"]),"left with 8 words or fewer",sum(z<=8 for z in LEN["left"]))
