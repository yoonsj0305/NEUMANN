"""Used worlds, with the truth: what is a box that stood? For each side alone: which law of the world, with at most one human word before and after, says that side's table"""
import pickle; from loop import *; import scan; D=pickle.load(open(B_+"/run/own.pkl","rb"))
def lang_(w): forget(); [made(scan.undump(dict(machine=h))) for h in D[w]["m"]]; [made(Word(q)) for q in dict.fromkeys(D[w]["P0"]) if len(names(q))>1]; return Bench2(D[w]["X"])
SV={}
for w in sys.argv[1:]:
    B=lang_(w); Im=Images(KBB); ids=lambda v:[vid(tuple(y)) if y is not None else -1 for y in v]; St=prepare(B,{n:ids(v) for n,v in D[w]["rows"].items()}); out=concepts(St,Im,St); Z=boxes(out,St,most=4); SV[w]=[dict(z,Ba_=shelf_prog(z["Ba"]),Bb_=shelf_prog(z["Bb"])) for z in Z]; words_={k:getattr(r,"p",None) for k,r in MADE.items()}
    opn={k:(k%NG if k>=2*NU else k) for z in Z for k in z["wa"][0]+z["wb"][0]}; print(w,{k:(UN[k] if k<13 else f"R{k-13}") if k<NU else ("cat" if (k-2*NU)//(2*NG)==0 else "il",["hole left","hole right"][(k-2*NU)//NG%2],OPND[(k-2*NU)%NG]) for k in opn},"words",words_)
    keep_=dict(MADE); forget(); d,M,C_,hid=WO.build(w); F=[flat_(h,hid) for h in hid]; W1=["id"]+UN
    def ap(q,v): return v if q=="id" or v is None else G.UNARY[q](v)
    with WO.On(M):
        for z in Z:
            line=[]
            for side in("a","b"):
                St_=St[z[side]][z["s"+side]]; T={}; q=z["Ba" if side=="a" else "Bb"]; R0=np.empty(WW,np.int32); L.shelfrow(q,P(R0)); T={val(int(R0[x])):val(int(St_[2][x])) for x in range(WW) if R0[x]>=0 and St_[2][x]>=0}; U=[u for u in T][:40]; g=[]
                for k,f in enumerate(F):
                    for pre in W1:
                        Y=[G.safe(f,ap(pre,u),[]) if ap(pre,u) is not None else None for u in U]
                        for post in W1:
                            e=sum(ap(post,y)==T[u] for y,u in zip(Y,U)); 
                            if e>=.8*len(U): g.append((round(e/len(U),2),post,k,pre))
                line.append((side,z[side],St_[1],sorted(g,reverse=True)[:4]))
            print("  ",round(z["score"]-z["price"]),"Ba",shelf_prog(z["Ba"]) ,"Bb",shelf_prog(z["Bb"]),line,flush=True)
    [(print("   true",n,C_[[i for i,c in enumerate(C_) if c[1]][n]][2])) for n in sorted({z[s] for z in Z for s in "ab"})]; print("   laws",{k:hid[k] for k in range(5,len(hid)) if not C_[k][1]})
pickle.dump(SV,open(B_+"/run/dev_boxes.pkl","wb"))
