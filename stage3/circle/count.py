"""A recount of what is stored; nothing is solved or searched. How many problems call each hidden operation, how much lies around it, and what the last loops left unsolved."""
import sys,json,os; H=os.path.dirname(os.path.abspath(__file__)); D=H+"/../neural/deep"; sys.path[:0]=[D]; os.chdir(D)
from worlds import build
def size(p): return 0 if p=="x" else (1+size(p[2]) if p[0]=="I" else 1+sum(size(c) for c in p[1:]))
tot=dict(ops=0,two=0,uses=[],un=0,one=0,out=[])
for w in("h3","h4","h5","h6","h7"):
    d,M,C,hid=build(w); po=[i for i,c in enumerate(C) if c[1]]
    def flat(p):                                                                                        # laws called inside are written out
        if p=="x": return "x"
        if p[0]=="I":
            def put(q,z): return z if q=="x" else ((q[0],q[1],put(q[2],z)) if q[0]=="I" else (q[0],)+tuple(put(c,z) for c in q[1:]))
            return put(flat(hid[p[1]]),flat(p[2]))
        return (p[0],)+tuple(flat(c) for c in p[1:])
    def names(p,a): return a if p=="x" else ([a.append(p[0])] and None) or [names(c,a) for c in p[1:]] and a
    P={}
    for n,i in enumerate(po):
        a=[]; f=flat(C[i][2]); names(f,a); P[n]=(f,[q for q in a if q in M],len(a))
    try: S={int(k) for k in json.load(open(f"run/D_w{w}.json"))["solved"]}
    except Exception as e: S=set(); print("no record",w,e)
    need=[n for n in P if P[n][1]]; left=[n for n in need if n not in S]; print(w,"problems",len(P),"need a hidden operation",len(need),"left by D",len(left))
    for m in M:
        u=[n for n in P if m in P[n][1]]; l=[n for n in u if n not in S]; only=[n for n in l if P[n][1]==[m]]; print("  ",m,"called by",len(u),"| still unsolved",len(l),"| of them it is the only hidden thing, once",len(only),"with around it",sorted(P[n][2]-1 for n in only)); tot["ops"]+=1; tot["two"]+=len(only)>=2; tot["uses"].append(len(l)); tot["out"]+=[P[n][2]-1 for n in only]
    tot["un"]+=len(left); tot["one"]+=sum(len(P[n][1])==1 for n in left)
import statistics as st
print("operations",tot["ops"],"| with two or more unsolved problems in which it is the only hidden thing",tot["two"],"| unsolved uses, median",st.median(tot["uses"]),"max",max(tot["uses"]),"| unsolved needing",tot["un"],"of which exactly one hidden call",tot["one"],"| steps around it",{k:tot["out"].count(k) for k in sorted(set(tot["out"]))})
