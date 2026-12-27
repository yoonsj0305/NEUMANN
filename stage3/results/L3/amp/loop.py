# used sealed worlds W1-W10 (already judged), exploratory: does material from failures start a chain? frozen search (abs_enum.attempt), frozen rule (abs_lang.form), tables of the last analysis (a6). Not the FAILEV treatment (no candidate is plugged in) and not its worlds.
#  ABS    recorded procedure at n=80                     RETRY  failed problems again with the current concepts, form again, until nothing changes
#  TABLE  RETRY + ten new tables per failed problem      CUT    like TABLE, but `form` only sees answers obtained without any concept
import sys,json,time,math
sys.path.insert(0,"/home/claude/neumann/stage3"); sys.path.insert(0,"../repform")
import abs_enum as E, abs_lang as L, a6
from a7sig import sig
X=a6.X; B="/home/claude/neumann/stage3/results/L3/abs/"; NUM=[4,60,1000,19500]
def tup(t): return t if isinstance(t,str) else tuple(tup(x) for x in t)
def tables(o):
    """solutions (term, observations) from new tables: the short term q on the problem's own table and the inner law on the new one"""
    off,sh=o["offset"],o["fit"]; T=sorted(a6.tables(off,sh),key=lambda z:sig(z[4]))[:10]
    for i,(b,q,inv,s,w) in enumerate(T):
        z=a6.smallest(off+s,w,3,14)
        if z is None or z[3] is None: continue
        t=X.layers(off+s,w)[z[1]]; ks=[n for n in sorted(t) if n-3 in t]; e=[t[n] for n in ks]
        if sig(e)*len(e)<=math.log2(NUM[min(3,X.ops(z[2]))]*3*(i+1))+5: continue
        p=a6.unfold(off,sh,q,inv,z[3]); sols=[]
        y={off+k:v for k,v in enumerate(sh)}; env=lambda tb,ns:{"x":[n for n in ns],"r1":[tb[n-1] for n in ns],"r2":[tb[n-2] for n in ns],"r3":[tb[n-3] for n in ns]}
        if not isinstance(q,int): sols.append((tup(q),env(y,[n for n in sorted(y) if n-3 in y])))
        sols.append((tup(z[2]),env(t,ks))); return p,sols
    return None
def run(g):
    F=json.load(open(B+"fit.json"))[g]; TR=json.load(open(B+"truth.json"))[g]; J={k:v["judged"] for k,v in TR["problems"].items()}; H=[c for c in TR["library"]]; raw=lambda b:L.PROBE.raw(tup(b)); hid={raw(h["body"]) for h in H if h["arity"]<=2}
    R={"world":g}; lang,S0,rows=L.Lang(),[],[]
    for i,o in enumerate(F["learn"]):
        E.MEMO.clear(); r,s=E.attempt(o,lang,1.0); rows.append((o,r))
        if s: S0.append((L.Solution(*s),bool(lang.c) and "c" in "".join(c for c in (r["s"] or "") if c=="c") and any(q["name"] in (r["s"] or "") for q in lang.c)))
        if i+1 in (10,20,40,80): lang=L.form([a for a,_ in S0])
    U0=[o for o,r in rows if r["p"] is None]; info=lambda l,extra={}:{"concepts":len(l.c),"hidden":len({raw(c["body"]) for c in l.c}&hid),"bodies":[(c["arity"],c["body"]) for c in l.c],**extra}
    R["ABS"]=info(lang,{"unsolved":len(U0),"answers":len(S0)}); libs={"ABS":lang}
    for arm in ("RETRY","TABLE","CUT"):
        cur,sols,U,hist=lang,[a for a,_ in S0],list(U0),[]; free=[]                       # free: answers obtained without any concept
        if arm=="CUT":
            for o in F["learn"]:
                E.MEMO.clear(); r,s=E.attempt(o,L.Lang(),1.0)
                if s: free.append(L.Solution(*s))
        for t in range(6):
            new=[];left=[];ok=0;bt=0
            for o in U:
                E.MEMO.clear(); r,s=E.attempt(o,cur,1.0)
                if s: new.append(("engine",L.Solution(*s),o)); ok+=r["p"]==J[o["id"]]; continue
                z=tables(o) if arm!="RETRY" else None
                if z: 
                    bt+=1; ok+=z[0]==J[o["id"]]
                    for q in z[1]:
                        if L.ops(q[0])>0: new.append(("table",L.Solution(*q),o))
                else: left.append(o)
            hist.append({"round":t+1,"answered":len(U)-len(left),"right":ok,"by tables":bt,"left":len(left)})
            if len(U)==len(left): break
            U=left
            if arm=="CUT": free+=[s for k,s,o in new if k=="table"]; mat=free
            else: sols+=[s for _,s,_ in new]; mat=sols
            nxt=L.form(mat); hist[-1].update(concepts=len(nxt.c),hidden=len({raw(c["body"]) for c in nxt.c}&hid),new=len({raw(c["body"]) for c in nxt.c}-{raw(c["body"]) for c in cur.c})); 
            same=nxt.key==cur.key; cur=nxt
            if same: break
        libs[arm]=cur; R[arm]=info(cur,{"rounds":hist})
    if len(sys.argv)>2:
        for arm,lg in libs.items():
            v=""
            for o in F["eval"]: E.MEMO.clear(); r,_=E.attempt(o,lg,1.0); v+="U" if r["p"] is None else "V" if r["p"]==J[o["id"]] else "W"
            R[arm]["eval"]=v
    return R
if __name__=="__main__":
    t=time.time(); r=run(sys.argv[1]); r["cpu"]=round(time.process_time(),1); json.dump(r,open(f"./loop_{sys.argv[1]}.json","w")); print(sys.argv[1],round(time.time()-t),{a:(r[a]["concepts"],r[a]["hidden"],r[a].get("rounds",""),r[a].get("eval","").count("V")) for a in ("ABS","RETRY","TABLE","CUT")},flush=True)
