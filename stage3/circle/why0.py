"""A recount, nothing is searched: why did the made operations open nothing? For every problem left after the first pass: what is still unknown in it, and how long is what is known around it, in words of the language and if the world's unspoken middle laws were words."""
import json,collections,statistics as st; from hole import *
def has(p,hid,M): return p!="x" and (p[0] in M or (has(hid[p[1]],hid,M) or has(p[2],hid,M) if p[0]=="I" else any(has(c,hid,M) for c in p[1:])))
def short(p,hid,M):
    """only laws that hide an unknown are written out; the others stay one word"""
    if p=="x": return "x"
    if p[0]=="I":
        q=short(p[2],hid,M); return put(short(hid[p[1]],hid,M),q) if has(hid[p[1]],hid,M) else ("L%d"%p[1],q)
    return (p[0],)+tuple(short(c,hid,M) for c in p[1:])
R=json.load(open("run/after_a.json"))+json.load(open("run/after_b.json")); C=collections.Counter(); know=[]; one=[]; made=0; hid_=0; firsts=0; need=0
for r in R:
    d,M,C_,hid=WO.build(r["world"]); po=[c for c in C_ if c[1]]; got={o["hidden"] for o in r["ops"] if o["hidden"]}; made+=len(r["ops"]); hid_+=len(got); U={k:v for k,v in M.items() if k not in got}
    for n in r["need"]:
        need+=1
        if str(n) in r["first"]: firsts+=r["first"][str(n)]["right"]; continue
        f=flat_(po[n][2],hid); c=[q for q in names(f) if q in U]; a=len(names(f)); s=len(names(short(po[n][2],hid,U))); touch=any(q in got for q in names(f))
        C["everything in it is known now" if not c else "one unknown call left" if len(c)==1 else "one operation unknown, called again" if len(set(c))==1 else "two or more unknown operations"]+=1; C["(calls something just made)"]+=touch
        if not c: know.append((a,s))
        elif len(c)==1: one.append((a-1,s-1))
print("needing",need,"right at the first pass",firsts,"| machines made",made,"of them a hidden operation itself",hid_); print(dict(C))
for t,z in(("everything known: words, words if middle laws were words",know),("one unknown call: the same around it",one)): print(t,"| median",st.median(a for a,_ in z) if z else None,st.median(b for _,b in z) if z else None,sorted(z))
G1=json.load(open("run/gate0_c1.json")); W={}; S=collections.defaultdict(list); wr={(l.split()[0],int(l.split()[1])):"written down" in l for f in("gate1_a","gate1_a2","gate1_b") for l in open(f"run/{f}.txt")}
for q in G1:
    w=q["world"]
    if w not in W: W[w]=WO.build(w)
    d,M,C_,hid=W[w]; po=[c for c in C_ if c[1]]; S[wr[w,q["problem"]]].append((q["around"],len(names(short(po[q["problem"]][2],hid,M)))-1))
for k,z in S.items(): print("written down" if k else "not written down",len(z),"| around it, words: median",st.median(a for a,_ in z),"| if middle laws were words",st.median(b for _,b in z),"| at most 4 then",sum(b<=4 for _,b in z))
