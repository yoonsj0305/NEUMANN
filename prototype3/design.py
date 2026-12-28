"""Changing a system, with the same moves that found it: take a part away, turn it round, replace it, connect it elsewhere, put a new holder in between.
What is wanted is said as a number to be made small, measured by running the system. Every change is judged on the system as discovered, and on the systems that did as well, so that a gain that rests on one reading of the data is not believed."""
from system import *
MOVES=["take away","turn round","replace the law","connect elsewhere","new holder between","make stronger or weaker"]
def moves(s,laws=("lin","diff","sat","const","input","off","root"),steps=(0.5,-0.5,1.5,-1.5)):
    """-> (what was done, the system) for every single change"""
    P=s.split(" | "); H=P[0]; L=[l.split() for l in P[1:]]; n=int(H.split()[0]); o=[]
    say_=lambda a:f"{a[0]} {a[1]} {a[2]} {a[3]}"
    for i,a in enumerate(L):
        if len(L)>1: o.append((f"take away: {say_(a)}"," | ".join([H]+[" ".join(q) for j,q in enumerate(L) if j!=i])))
        if a[1]=="->" and a[0]!="-1" and a[2]!="-1":
            b=list(a); b[0],b[2]=a[2],a[0]; o.append((f"turn round: {say_(a)}"," | ".join([H]+[" ".join(q if j!=i else b) for j,q in enumerate(L)])))
        for w in laws:
            if w!=a[3] and (w not in("input","off") or a[0]=="-1") and (w not in("diff",) or a[2]!="-1"):
                b=a[:3]+[w]+a[4:4+(2 if w=="sat" else 1)]
                while len(b)<4+(2 if w=="sat" else 1): b.append("-0.5")
                o.append((f"replace the law of {say_(a)} by {w}"," | ".join([H]+[" ".join(q if j!=i else b) for j,q in enumerate(L)])))
        for k in range(-1,n):
            for e in(0,2):
                if k!=int(a[2-e]) and k!=int(a[e]) and not(e==0 and k<0 and a[3] not in("const","input","off")):
                    b=list(a); b[e]=str(k); o.append((f"connect {'what feeds' if e==0 else 'where it goes'} of {say_(a)} to {'outside' if k<0 else 'holder '+str(k)}"," | ".join([H]+[" ".join(q if j!=i else b) for j,q in enumerate(L)])))
        for d in steps: b=list(a); b[4]=f"{float(a[4])+d:.5g}"; o.append((f"{'stronger' if d>0 else 'weaker'} ({abs(d):.1f}) {say_(a)}"," | ".join([H]+[" ".join(q if j!=i else b) for j,q in enumerate(L)])))
    h=H.split(); # a holder put in between: what arrived now arrives through it
    for i,a in enumerate(L):
        if a[1]=="->" and int(a[2])>=0:
            b=list(a); b[2]=str(n); c=[str(n),"->",a[2],"lin","-0.5"]; o.append((f"a new holder between {say_(a)}"," | ".join([" ".join([str(n+1)]+h[1:]+["0"])]+[" ".join(q if j!=i else b) for j,q in enumerate(L)]+[" ".join(c)])))
    return o
def judge(M,goal,s=None,systems=None,**kw):
    """goal(run) -> a number to be made small. run(s) gives every holder over time"""
    S=systems if systems is not None else [s or M.s]+list(M.alt); o=[]
    for q in S:
        try: o.append(float(goal(lambda d=None,q=q:run(d or M.rec,q))))
        except Exception: o.append(np.inf)
    return np.array(o)
def improve(M,goal,sec=30.,log=print,keep=6,rounds=3,**kw):
    """-> the changes that are better on the system as discovered and on every other that did as well"""
    t0=time.process_time(); base=judge(M,goal); cur=[(float(base[0]),M.s,"as found")]; seen={shape(M.s,M.G)}; out=[]
    for r in range(rounds):
        nxt=[]
        for v0,s0,why in cur[:keep]:
            for what,z in moves(s0):
                if time.process_time()-t0>sec: break
                k=shape(z,M.G)
                if k in seen: continue
                seen.add(k); f,z2=fit(M.rec,z,8)
                if f>1e29: continue
                v=judge(M,goal,s=z2,systems=[z2]); nxt.append((float(v[0]),z2,why+" / "+what if why!="as found" else what))
        if not nxt: break
        nxt.sort(key=lambda a:a[0]); cur=nxt[:keep]
        for v,z,why in cur[:keep]:
            if v<base[0]:
                V=judge(M,goal,systems=[z]+[fit(M.rec,z,8)[1] for _ in()]); A=[]
                for alt in M.alt[:6]: # the same change made to another system that did as well
                    try: A.append(judge(M,goal,systems=[fit(M.rec,alt,0)[1]])[0])
                    except Exception: pass
                out.append(dict(why=why,s=z,value=v,base=float(base[0]),sure=float(np.mean(base[1:]>v)) if len(base)>1 else None))
    out=sorted({d["why"]:d for d in out}.values(),key=lambda d:d["value"])[:keep]
    for d in out: # what the change does to every system that did as well on the data
        V=[]
        for b in [M.s]+list(M.alt):
            for what,z in moves(b):
                if what==d["why"].split(" / ")[0]:
                    f,z2=fit(M.rec,z,8); V.append(judge(M,goal,systems=[z2])[0]-judge(M,goal,systems=[fit(M.rec,b,8)[1]])[0]); break
        d["agree"]=float(np.mean(np.array(V)<0)) if V else None; d["others"]=len(V)
    if log: log(f"  {len(seen)} changes tried; {len(out)} better than what is there ({time.process_time()-t0:.0f} s)")
    return out
