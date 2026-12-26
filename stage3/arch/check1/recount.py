"""Second count, other code, no shared functions: re-executes every new answer on fresh inputs and rebuilds the table at equal compute by its own reading of the files.  python3 recount.py run"""
import sys,json,ast,math,random,os
D=sys.argv[1]; R=os.path.dirname(os.path.abspath(__file__))+"/../../results/LOOP2/"; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+"/../.."); import loop2 as G      # only for the worlds' true programs
def il(a,b):
    o=[]
    for i in range(max(len(a),len(b))): o+=list(a[i:i+1])+list(b[i:i+1])
    return tuple(o)
LU=dict(rev=lambda a:tuple(reversed(a)),sort=lambda a:tuple(sorted(a)),tail=lambda a:a[1:],init=lambda a:a[:max(0,len(a)-1)],evens=lambda a:tuple(a[i] for i in range(0,len(a),2)),odds=lambda a:tuple(a[i] for i in range(1,len(a),2)),rotl=lambda a:a[1:]+a[:1],rotr=lambda a:a[-1:]+a[:-1],dup=lambda a:tuple(t for t in a for _ in "ab"),dedup=lambda a:tuple(t for i,t in enumerate(a) if t not in a[:i]),head=lambda a:a[:1],last=lambda a:a[-1:],inc=lambda a:tuple((t+1)%4 for t in a)); LB=dict(cat=lambda a,b:a+b,il=il)
IU=dict(inc=lambda n:n+1,dec=lambda n:max(0,n-1),dbl=lambda n:2*n,half=lambda n:n//2,sq=lambda n:n**2,isqrt=math.isqrt,tri=lambda n:n*(n+1)//2,popc=lambda n:bin(n).count("1"),lg=lambda n:n.bit_length()); IB=dict(add=lambda a,b:a+b,sub=lambda a,b:max(0,a-b),max=max,min=min)
def ev(p,x,U,B,H):
    if p=="x": return x
    if p[0]=="I": return ev(H[p[1]],ev(p[2],x,U,B,H),U,B,H)
    a=[ev(c,x,U,B,H) for c in p[1:]]; return U[p[0]](*a) if len(a)==1 else B[p[0]](*a)
tot={}; rnd=random.Random(99); wrong=0
for d in("int","list"):
    U,B=(IU,IB) if d=="int" else (LU,LB)
    for w in range(1,6):
        n=json.load(open(f"{D}/{d}_w{w}.json")); f=json.load(open(f"{R}F_{d}_latent_w{w}.json")); G.set_domain(d); C,_=G.make_world(f["seed"],"latent"); H=[p for *_,p in C]
        X=[rnd.randrange(1024,10**6) for _ in range(200)] if d=="int" else [tuple(rnd.randrange(4) for _ in range(rnd.randint(20,30))) for _ in range(200)]
        def right(A):
            nonlocal_bad=0; s=set()
            for i,v in A.items():
                bad=sum(ev(ast.literal_eval(v["prog"]) if v["prog"]!="'x'" else "x",x,U,B,H)!=ev(H[int(i)],x,U,B,H) for x in X)
                if bad==0: s.add(int(i))
            return s
        rf,rv=right(n["F"]),right(n["V"]); wrong+=len(n["F"])+len(n["V"])-len(rf)-len(rv); cv=sum(l["V_cpu"] for l in n["levels"]); b=json.load(open(f"{R}B_{d}_latent_w{w}.json")); m=json.load(open(f"{R}L8_{d}_latent_w{w}.json")); T=min(cv,b["cpu"]*n["ratio"])
        def old(r):
            c=0; s=set(); g={int(i) for i,v in r["solved"].items() if v["final_exact"]}
            for h in r["hist"]:
                c+=h["cpu"]*n["ratio"]
                if c>T*1.0001: break
                s|=g&set(h["solved_now"])
            return s
        def new(a,ok):
            c=0; s=set()
            for l in n["levels"]:
                if a not in l["arms"]: continue
                c+=l[a+"_cpu"]
                if c>T*1.0001: break
                s|=ok&set(l[a+"_new"])
            return s
        z=(new("F",rf),old(m),new("V",rv),old(b)); t=tot.setdefault(d,[0]*5)
        for j,s in enumerate(z): t[j]+=len(s)
        t[4]+=len(z[3]-z[0]-z[1]-z[2])
for d,t in tot.items(): print(d,"at equal compute N M V C",t[:4],"extra",t[3]-t[1]-t[2]+t[0],"only the combination",t[4])
print("new answers that fail on 200 fresh inputs:",wrong)
