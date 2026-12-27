"""The evaluator: the only file that reads the hidden laws of the five worlds, after all choices are written.  python3 judge5.py <worlds> <choices.json> [n self-made worlds to compare laws with]"""
import sys,os,json,itertools,collections
H=os.path.dirname(os.path.abspath(__file__)); S_=H+"/../.."; sys.path[:0]=[S_,S_+"/arch/discovery",H]; import numpy as np, loop2 as G; from window import worlds,callers
D,R=sys.argv[1],json.load(open(sys.argv[2])); W={w:(C,hs,posed,sb,so) for n,w,C,hid,seed,hs,posed,sb,so in worlds() if n=="LOOP-2 list"}; G.set_domain("list"); OP=G.LIST["U"]; BI=G.LIST["B"]; Z=[()]; f=[()]
for _ in range(3): f=[t+(c,) for t in f for c in range(4)]; Z+=f
def ev(p,u,C):
    if u is None: return None
    if p=="x": return u
    a=[ev(p[2],u,C)] if p[0]=="I" else [ev(c,u,C) for c in p[1:]]
    if None in a: return None
    r=ev(C[p[1]][2],a[0],C) if p[0]=="I" else (OP if len(a)==1 else BI)[p[0]](*a); return None if r is None or len(r)>48 else r
one=lambda o,v:None if v is None else (lambda r:None if len(r)>48 else r)(OP[o](v))
def forms(h,C): p=lambda u:ev(("I",h,"x"),u,C); return [[p(u) for u in Z]]+[[one(o,p(u)) for u in Z] for o in OP]+[[p(one(o,u)) for u in Z] for o in OP]
FM={(w,h):forms(h,C) for w,(C,hs,*_) in W.items() for h in hs}; Y={}; NEED={}; SAME={}
for w,(C,hs,posed,sb,so) in W.items():
    d=np.load(f"{D}/w{w}.npz"); A=d["table"]; ix={tuple(v):i for i,v in enumerate(json.load(open(f"{D}/w{w}_vals.json")))}
    def mark(rows):
        ok=np.zeros(len(A),bool)
        for r in rows: q=np.array([ix.get(v,-7) for v in r]); ok|=((A==q)|(A<0)).all(1)
        return ok
    nd=[h for h in hs if any(i not in sb and i in so for i in callers(C,posed,h))]; NEED[w]=nd; m={h:mark(FM[w,h]) for h in hs}; fo=mark([r for (w2,h),F in FM.items() if w2!=w for r in F]); Y[w]={h:m[h]&~fo for h in nd}; own=d["own"].astype(int); on={h:np.isin(own,[posed.index(i) for i in callers(C,posed,h)]) for h in hs}
    p=d["pairs"].astype(int); SAME[w]=np.array([any((m[h]&~fo&on[h])[a] and (m[h]&~fo&on[h])[b] for h in hs) for a,b in p]) if len(p) else np.zeros(0,bool)
def auc(s,y): s=np.asarray(s,float); u,v,c=np.unique(s,return_inverse=True,return_counts=True); r=(np.cumsum(c)-(c-1)/2)[v]; p=y.sum(); return (r[y].sum()-p*(p+1)/2)/max(p*(len(y)-p),1)
tot=sum(map(len,NEED.values())); print("needed",tot,"| middles marked",sum(int(np.any(list(Y[w].values()),0)[np.load(f'{D}/w{w}.npz')['free'][np.load(f'{D}/w{w}.npz')['own'].astype(int)]].sum()) for w in Y),"| agreeing pairs",sum(map(len,SAME.values())),"of the same law",int(sum(s.sum() for s in SAME.values()))); found={}
rr=np.random.default_rng(3); x=[]
for _ in range(300):
    c=0
    for w in Y:
        d=np.load(f"{D}/w{w}.npz") if _==0 else d5[w]
        if _==0: d5=globals().setdefault("d5",{}); d5[w]=d={k:d[k] for k in("own","free")}
        o=d["own"]; k=rr.permutation(np.nonzero(d["free"][o.astype(int)])[0]); per=collections.Counter(); pk=[]
        for i in k:
            if per[o[i]]<2: per[o[i]]+=1; pk.append(i)
            if len(pk)==10: break
        c+=sum(Y[w][h][pk].any() for h in NEED[w])
    x.append(c)
print("random, mean of 300: %.1f"%np.mean(x))
for nm,r in R.items():
    by=[sum(bool(Y[w][h][r[str(w)]["pick"]].any()) for h in NEED[w]) for w in Y]; found[nm]=sum(by); a=[]
    for w in Y: d=d5[w]; q=d["free"][d["own"].astype(int)]; a.append(round(float(auc(np.array(r[str(w)]["score"])[q],np.any(list(Y[w].values()),0)[q])),2))
    nr=[round(float(auc(r[str(w)]["near"],SAME[w])),2) for w in Y if "near" in r[str(w)] and SAME[w].any()]; print(f"{nm:5s} needed laws found {sum(by):2d} of {tot} {by} | AUC {a}"+(f" | same law against coincidence among agreeing pairs {nr}" if nr else ""))
n=sorted(v for k,v in found.items() if k[0]=="N")
if len(n)==3 and "L0" in found: print("I0:","넘음" if n[1]>=10 and n[1]>=found["L0"]+3 else "미달",f"(reader, middle of three seeds {n[1]}; needs 10 and linear {found['L0']} + 3)")
if len(sys.argv)>3:
    import selfworld as Q; X=[]; k={tuple(map(str,r)) for F in FM.values() for r in F}; c=t=0
    for s in range(int(sys.argv[3])):
        try: law,_,_=Q.make(f"train{s}",Z[:1])
        except Exception: continue
        for p in law: t+=1; c+=tuple(map(str,[Q.ev(p,u,law) for u in Z])) in k
    print("laws the system hid for itself that equal a tested law, up to one step:",c,"of",t)
