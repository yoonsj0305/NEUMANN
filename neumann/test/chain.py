"""Did one discovery make the next one possible, and that one the next? python3 test/chain.py <out.json> <scatter> <life folder> ...
A life remembers from which earlier discovery each word came first. Where three stand in a row (a gave b a word, b gave c a word), each link is cut on its own: is b understood without a, c without b? Everything else that was known at that time stays. A row counts only if both links hold: with the earlier one it is understood, without it is not."""
import sys,os,json,copy,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.environ.get("NEUMANN",T_+"/.."),T_]
import others; from life import lab_; from neumann import Neumann,spoken
def met(p,S,sc):
    n=Neumann(""); n.store.facts["sayings"]=S
    try: A,_=n.explore(lab_(p,sc),p["U"][0],[f"u{j+1}" for j in range(p["d"])],frm="again "+p["id"],keep=False); L=[bool(a.law or getattr(a,"known",False)) and z<.03 for a,z in zip(A.values(),others.rights(p,spoken(A)))]
    except Exception: L=[False]*p["d"]
    return L
if __name__=="__main__":
    P={p["id"]:p for p in others.load("life")}; sc=float(sys.argv[2]); O=[]; seen={}
    def link(S,x,y): # is x understood with all that was known before it; and without y?
        i=next(k for k,z in enumerate(S) if z["seen"]==x); k=(x,y,tuple(z["seen"] for z in S[:i]))
        if k not in seen: seen[k]=[met(P[x],copy.deepcopy([z for z in S[:i] if z["seen"]!=w]),sc) for w in(None,y)]
        a,b=seen[k]; return a,b,sum(a)>sum(b)
    for h in sys.argv[3:]:
        S=json.load(open(h+"/store.json"))["facts"]["sayings"]; D={z["seen"]:z for z in S}; rows=[(a,b,c["seen"]) for c in S for b in c["owes"] if b in D for a in D[b]["owes"] if a in D]; rows=[r for r in rows if len({*r})==3 and all(q in P for q in r)]; good=[]
        for a,b,c in rows:
            x=link(S,b,a); y=link(S,c,b) if x[2] else (None,None,False); O.append(dict(life=h,row=[a,b,c],first=x,second=y)); good+=[(a,b,c)] if x[2] and y[2] else []
        print(h,"rows of three",len(rows),"first link holds",len({o["row"][1] for o in O if o["life"]==h and o["first"][2]}),"both hold",len(good),good,"deepest",max(z.get("depth",0) for z in S),flush=True); json.dump(O,open(sys.argv[1],"w"),indent=0)
