"""Diagnosis, not a gate: problems the system makes for itself with exactly one, two or three outside steps. Does partial credit carry through a longer way?  python3 deeper.py <weights> <each> <out>"""
from form import *; from learn import own_machine; import pickle,collections
W=pickle.load(open(sys.argv[1],"rb")); J=[Short(),Follow(),Whole(),Learned("linear",W["linear"]),Learned("network",W["network"])]; ex=Exact(); B=Bench(questions("deeper")); r=random.Random("deeper problems"); R=[]
for depth in(1,2,3):
    k=0
    while k<int(sys.argv[2]):
        m=own_machine(r); b=int(2**(r.random()*math.log2(KB)))-1; f=sub(("M9","x"),shelf_prog(b))
        for _ in range(depth):
            if r.random()<.55: f=(r.choice(UN),f)
            else: g=shelf_prog(int(2**(r.random()*math.log2(NOG)))-1); f=(r.choice(BI),)+((f,g) if r.random()<.5 else (g,f))
        M={"M9":m}
        with WO.On(M): y=[G.safe(f,x,[]) for x in B.X]
        if len(set(y))<20 or None in y: continue
        B.start([vid(v) for v in y]); t,why=truth(B,f,M); o=np.empty(8,np.int32)
        if not t or len(set(t[0]))<depth+1 or L.onshelf(P(B.row0),P(o),8): continue
        T=B.pairs(B.holes(t[2][0])[0],t[2][1])
        if not ex([T])[0]: continue                                                                    # only those whose hole the exact part can fill once it is there
        k+=1; q={}
        for j in J:
            s,cpu=search(B,j); at,kept=survive(B,s,t[0],t[1]); E=list(zip(B.X,y)); z,n,c2=settle(B,E,s,ex); right=None
            if z:
                with WO.On(M): Y=[G.run(f,x,[]) for x in LG]
                G.UNARY["T0"]=z[1]; right=all(G.run(z[2](("T0","x")),x,[])==v for x,v in zip(LG,Y)); G.UNARY.pop("T0")
            q[j.name]=dict(kept=kept,at=at,right=right,cpu=round(cpu+c2,2))
        R.append(dict(depth=depth,arms=q))
    for a in q: z=[x["arms"][a] for x in R if x["depth"]==depth]; print(f"outside steps {depth} | {a:24s} kept {sum(x['kept'] for x in z)} right {sum(x['right'] is True for x in z)} wrong {sum(x['right'] is False for x in z)} of {len(z)} | cpu {sum(x['cpu'] for x in z):.0f}",flush=True)
json.dump(R,open(sys.argv[3],"w"),default=int)
