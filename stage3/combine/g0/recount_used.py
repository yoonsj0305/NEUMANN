"""Second count of G0, written before the results were read and sharing no counting code with judge.py: own evaluator of programs, truth recomputed from the generator's programs, own finder of one-hole parts (by values, not by terms).
  python3 recount.py <folder>"""
import sys,json,ast,math,random
D=sys.argv[1]; U={"inc":lambda n:n+1,"dec":lambda n:n-1 if n else 0,"dbl":lambda n:n+n,"half":lambda n:n>>1,"sq":lambda n:n*n,"isqrt":math.isqrt,"tri":lambda n:n*(n+1)//2,"popc":lambda n:bin(n).count("1"),"lg":lambda n:n.bit_length()}
B={"add":lambda a,b:a+b,"sub":lambda a,b:a-b if a>b else 0,"max":max,"min":min}; big=10**80
P=lambda s:s if s=="x" else ast.literal_eval(s)
def ev(p,x,I,H,trace=None):
    """value of a program; trace collects the value of every written-out subterm"""
    if p=="x": v=x
    elif p[0] in "IH":
        a=ev(p[2],x,I,H,trace); v=None if a is None else ev(I[p[1]] if p[0]=="I" else H[p[1]],a,I if p[0]=="I" else H,H,trace)
    else:
        a=[ev(c,x,I,H,trace) for c in p[1:]]; v=None if None in a else (U[p[0]](*a) if len(a)==1 else B[p[0]](*a))
        if v is not None and v>big: v=None
    return v
def flat(p,I):
    """learned laws written out"""
    if p=="x": return p
    if p[0]=="I": return put(flat(I[p[1]],I),flat(p[2],I))
    if p[0]=="H": return ("H",p[1],flat(p[2],I))
    return (p[0],)+tuple(flat(c,I) for c in p[1:])
put=lambda b,u:u if b=="x" else ("H",b[1],put(b[2],u)) if b[0]=="H" else (b[0],)+tuple(put(c,u) for c in b[1:])
sub=lambda p:[p]+([] if p=="x" else sub(p[2]) if p[0]=="H" else [s for c in p[1:] for s in sub(c)])
def without(t,u,z,H):
    """t computed when every occurrence of the inner term u is replaced by the input z; the original input must not be touched ("no")"""
    if t==u: return z
    if t=="x": return "no"
    if t[0]=="H":
        a=without(t[2],u,z,H); return a if a in(None,"no") else ev(H[t[1]],a,H,H)
    a=[without(c,u,z,H) for c in t[1:]]
    if "no" in a: return "no"
    if None in a: return None
    v=U[t[0]](*a) if len(a)==1 else B[t[0]](*a); return None if v>big else v
def holds(p,h,H,T):
    S=list(dict.fromkeys(sub(p))); want=[ev(H[h],z,H,H) for z in T]
    for t in S:
        if t=="x": continue
        for u in dict.fromkeys(sub(t)):
            if u==t: continue
            ok=True
            for z,w in zip(T,want):
                if without(t,u,z,H)!=w: ok=False; break
            if ok: return True
    return False
N=U5=L4=NEW=MAT=0; n5=n4=n2=0; r=random.Random("second count")
T=[r.randrange(0,64) for _ in range(20)]+[r.randrange(64,10**6) for _ in range(20)]; big_in=[r.randrange(1024,10**6) for _ in range(60)]
for k in (1,2,3,4):
    d=json.load(open(f"{D}/w{k}.json")); C=[P(s) for s in d["concepts"]]; I=[P(s) for s in d["inv"]]; lv=d["levels"]; par={}
    def calls(p): return set() if p=="x" else ({p[1]}|calls(p[2])) if p[0]=="I" else set().union(*(calls(c) for c in p[1:]))
    hid=[i for i,l in enumerate(lv) if l in(2,4)]; own={h:[i for i in d["learn"] if lv[i]==lv[h]+1 and h in calls(C[i])] for h in hid}; ev5=[i for i in d["eval"] if lv[i]==5]; n5+=len(ev5)
    def right(v,extra=()):
        J=I+[tuple(e) for e in extra]; return {int(i) for i,s in v.items() if all(ev(P(s["prog"]),x,J,C)==ev(C[int(i)],x,C,C) for x in big_in)}
    q=d["passes"]; a={n:right(q[n]["solved"],q[n]["extra"]) if isinstance(q.get(n),dict) else set() for n in("eight times e5","both given e5","plain l5+e5","layer2 given l5")}; base=right(d["solved"]); N+=len(a["eight times e5"]); U5+=len(a["both given e5"])
    l5={i for i in d["learn"] if lv[i]==5}; NEW+=len(a["layer2 given l5"]-a["plain l5+e5"])-len((a["plain l5+e5"]&l5)-a["layer2 given l5"]); ans=[flat(P(s["prog"]),I) for s in d["solved"].values()]
    for h in hid:
        if lv[h]==4: n4+=1; L4+=len(set(own[h])&(base|a["layer2 given l5"]))>=2
        else: n2+=1; MAT+=sum(holds(p,h,C,T) for p in ans)>=2
print(f"second count: 1 {N}/{n5} | 2 {U5}/{n5} | 3 {L4}/{n4} and {NEW} | 4 {MAT}/{n2}")
