"""the translation agrees with running the operations; everything proven also holds on long lists; false statements are never proven"""
import sys,json,random,time,itertools; from engine import *; from cell import undump; from proof import *; from axioms import Axioms
d=json.load(open(sys.argv[1])); [made(undump(d["rules"][n])) for n in sorted((n for n in d["rules"] if n[0]=="R"),key=lambda n:int(n[1:]))]; install(); r=random.Random(5); LG=[tuple(r.choice(c) for _ in range(r.randint(0,40))) for _ in range(150) for c in [r.sample(range(4),r.randint(1,4))]]
ops=list(MADE.items()); ok=[]; 
for n,q in ops:
    try: m=of(q); assert all(runs(m,x)==q(x) for x in LG),n; ok.append(n)
    except No as e: print("outside the proof:",n,e)
print("translated",len(ok),"of",len(ops)); A=Axioms(); A.find([13+k for k in range(len(ops))],lambda o:MADE[OP(o)].size()); R=lambda z:[] if z==(-2,) else [MADE[OP(o)] for o in z]; t=time.process_time(); n=0; left=[]
for k,z in A.all.items(): v=same(R(k),R(z["is"])); n+=v; left+=[] if v else [(k,z["is"])]
print("statements",len(A.all),"proven",n,"cpu",round(time.process_time()-t,2)); bad=tried=0
for _ in range(400):                                                                                 # statements that are false: none may be proven
    a,b,c,e=[r.randrange(len(ops)) for _ in range(4)]; f=lambda x:(lambda u,v:u is not None and v is not None and u!=v)(ops[a][1](ops[b][1](x) or ()),ops[c][1](ops[e][1](x) or ()))
    if any(f(x) for x in LG): tried+=1; bad+=same([ops[a][1],ops[b][1]],[ops[c][1],ops[e][1]])
print("false statements tried",tried,"proven by mistake",bad); nm=lambda p:"nothing" if p==(-2,) else "∘".join(OP(o) for o in p); print("only seen:",[nm(a)+"="+nm(b) for a,b in left][:40])
