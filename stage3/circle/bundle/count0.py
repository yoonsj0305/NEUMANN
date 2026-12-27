"""Before anything is run: what could middle laws open at all? From the stored definitions and the record of the first pass. Nothing is searched."""
import sys,os; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))+"/.."]
from hole import *; import collections; C=collections.Counter(); R=json.load(open(H0+"/run/after_a.json"))+json.load(open(H0+"/run/after_b.json"))
def hides(p,hid,U): return p!="x" and (p[0] in U or (hides(hid[p[1]],hid,U) or hides(p[2],hid,U) if p[0]=="I" else any(hides(c,hid,U) for c in p[1:])))
def words(p,hid,G_):
    """the program in words: a given law stays one word, every other law is written out"""
    if p=="x": return "x"
    if p[0]=="I": q=words(p[2],hid,G_); return (f"L{p[1]}",q) if p[1] in G_ else put(words(hid[p[1]],hid,G_),q)
    return (p[0],)+tuple(words(c,hid,G_) for c in p[1:])
def calls(p,hid,a):
    if p=="x": return a
    if p[0]=="I": a.add(p[1]); calls(hid[p[1]],hid,a); return calls(p[2],hid,a)
    [calls(c,hid,a) for c in p[1:]]; return a
if __name__=="__main__":
    tot=0
    for r in R:
        d,M,C_,hid=WO.build(r["world"]); po=[c for c in C_ if c[1]]; got={o["hidden"] for o in r["ops"] if o["hidden"]}; U={k for k in M if k not in got}; mid=[(i,c[0]) for i,c in enumerate(C_) if not c[1]]
        if r is R[0]: print("levels of one world",[(i,c[0],c[1]) for i,c in enumerate(C_)],"laws",len(hid)); 
        F=[flat_(h,hid) for h in hid]; idx={}
        solved={int(n) for n,v in r["first"].items() if v["right"]}; un=[i for i,c in enumerate(C_) if not c[1]]; K=[i for i in un if not hides(hid[i],hid,U)]; B=[i for i in un if i not in K]; print(r["world"],"unspoken laws",len(un),"of known things only",len(K),"hiding something unknown",len(B),"| hidden operations unknown",len(U),"| solved",len(solved))
        left=[n for n in range(len(po)) if n not in solved]; own={i for i,c in enumerate(C_) if c[1] and [j for j,k in enumerate([q for q,c2 in enumerate(C_) if c2[1]]) if k==i][0] in solved}
        for n in left:
            f=flat_(po[n][2],hid); nd=n in r["need"]; c=[q for q in names(f) if q in U]; cl=calls(po[n][2],hid,set()); z=lambda G_:len(names(words(po[n][2],hid,G_)))
            k="needs a hidden operation" if nd else "never needed one"; u="0" if not c else "1" if len(c)==1 else "1x" if len(set(c))==1 else "2+"; tot+=1
            C[k,"unknown",u]+=1; C[k,"unknown",u,"calls a K law"]+=bool(cl&set(K)); C[k,"unknown",u,"words now / own answers / +K / +all laws",(min(z(set()),13),min(z(own),13),min(z(own|set(K)),13),min(z(own|set(un)),13))]+=1
    for k,v in sorted(C.items(),key=str): print(v,k)
