"""The evaluator. Only this file, and only after every candidate is written, sees the world.   python3 score.py <folder>"""
import sys,os,json,collections,itertools
H=os.path.dirname(os.path.abspath(__file__)); S=H+"/../../.."
def forms(G,h,hid):
    """the principle itself ("p") and the principle with one unary operation on one side, on either party"""
    p=lambda u:None if u is None else G.safe(("H",h,"x"),u,hid); ap=lambda o,v:None if v is None else G.safe((o,"x"),v,hid); F={"p":p}
    for o in G.UNARY: F[o+" after p"]=lambda u,o=o:ap(o,p(u)); F["p after "+o]=lambda u,o=o:p(ap(o,u))
    return F
def load(D,a,w):
    f=f"{D}/{a}_w{w}.json"; return json.load(open(f)) if os.path.exists(f) else None
if __name__=="__main__":
    sys.path[:0]=[S,H+"/../../discovery"]; import loop2 as G; from window import worlds,callers
    D=sys.argv[1]; W={w:(C,hid,hs,posed,sb,so) for n,w,C,hid,seed,hs,posed,sb,so in worlds() if n=="LOOP-2 list"}; G.set_domain("list"); arms=["D","S1","S2_20000","S2_60000","S2_200000","R"]; found={a:collections.Counter() for a in arms}; cpu=collections.defaultdict(dict); need={}; pairs=collections.Counter(); lines=[]
    for w,(C,hid,hs,posed,sb,so) in W.items():
        G.HIDDEN=hid; need[w]=[h for h in hs if any(i not in sb and i in so for i in callers(C,posed,h))]; F={h:forms(G,h,hid) for h in hs}; call={h:set(callers(C,posed,h)) for h in hs}
        for a in arms:
            r=load(D,a,w)
            if r is None: continue
            cpu[a][w]=r["cpu"]; got=collections.defaultdict(set); hit=0
            for n,z in enumerate(r["chosen"]):
                t=[(tuple(u),tuple(v)) for u,v in z["table"]]; m={h:[k for k,g in F[h].items() if len(t)>=8 and all(g(u)==v for u,v in t)] for h in hs}; m={h:k for h,k in m.items() if k}; hit+=any(h in need[w] for h in m)
                for h,k in m.items(): got[h].add("p" if "p" in k else "form")
                ps=[posed[p] for p in z["problems"]]; sh=[h for h in hs if len(call[h]&set(ps))>=2]
                if a=="D": pairs["chosen"]+=1; pairs["chosen, its problems share a hidden principle"]+=bool(sh); pairs["chosen, share one and the middle is it"]+=any(h in m for h in sh)
                lines.append(f"{a} world {w} #{n}: problems {ps} places {len(t)} share {sh} is {m}" if a!="R" else "") 
            if a=="R": found[a]["mean needed forms in 10 draws x1000"]+=round(1000*hit/len(r["chosen"])*10); continue
            found[a]["needed, itself"]+=sum("p" in got.get(h,()) for h in need[w]); found[a]["needed, itself or one step away"]+=sum(h in got for h in need[w]); found[a]["all hidden, itself or one step away"]+=len(got); found[a]["candidates"]+=len(r["chosen"]); found[a]["candidates that are a needed one"]+=hit; found[a]["questions"]+=r["count"]["asked"]; found[a]["w%d"%w]=sum(h in got for h in need[w])
            if a=="D":
                for i,j,n1,n2 in r["stat"]["bits"]:
                    s_=any({posed[i],posed[j]}<=call[h] for h in hs); k="sharing" if s_ else "not sharing"; pairs["problem pairs "+k]+=1; pairs["agreeing middles, "+k]+=n1; pairs["above the cut for chance, "+k]+=n2
    print("\n".join(l for l in lines if l)); print("needed principles by world",{w:len(v) for w,v in need.items()},"=",sum(map(len,need.values())))
    for a in arms: print(a,dict(found[a]),"| CPU",round(sum(cpu[a].values())),{w:round(c) for w,c in cpu[a].items()})
    print("pairs",dict(pairs)); done=all(w in cpu[a] for a in arms for w in W); K="needed, itself or one step away"; d=found["D"][K]; fair=[a for a in arms[2:5] if sum(cpu[a].values())<=1.1*sum(cpu["D"].values())]; best=max([found["S1"][K]]+[found[a][K] for a in fair]); print("alone arms within 1.1 of D's CPU:",fair,"| best alone",best); print("G1:","미정" if not done else "넘음" if d>=6 and d>=2*best else "미달",f"(D {d} of 18, needs 6 and twice {best})")
