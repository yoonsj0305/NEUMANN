"""Among HDI's published Lorenz starts (x,y seen, z hidden, degrees 1,2,2) with a near-best fit: is the law the true one? python3 -I hdi_law.py <repo>
The hidden column h may be any z = a h + b + c x + d y (all four keep the equations at degree 2). a,b,c,d are read off the fitted y-equation, then every other coefficient is compared.
Error of a law = size of the coefficient differences / size of the coefficients, each weighted by the typical size of its term (x,y ~ 8, h ~ 1).
'plain' = the same comparison when only size and origin (a,b) are allowed, as in contract v0.1."""
import csv,sys,math
r=csv.reader(open(sys.argv[1]+"/examples/lorenz_3D_noise0_sweep_results.csv"),delimiter="\t");next(r)
M=[(0,0,0),(1,0,0),(0,1,0),(0,0,1),(2,0,0),(1,1,0),(1,0,1),(0,2,0),(0,1,1),(0,0,2)]
W=[8.0**(m[0]+m[1]) for m in M]
def mul(p,q):
    o={}
    for a,u in p.items():
        for b,v in q.items(): k=tuple(i+j for i,j in zip(a,b)); o[k]=o.get(k,0)+u*v
    return o
def add(*T):
    o={}
    for k,p in T:
        for a,u in p.items(): o[a]=o.get(a,0)+k*u
    return o
X={(1,0,0):1.};Y={(0,1,0):1.}
def true(a,b,c,d):
    Z={(0,0,1):a,(0,0,0):b,(1,0,0):c,(0,1,0):d}; x1=add((10,Y),(-10,X)); y1=add((28,X),(-1,Y),(-1,mul(X,Z))); z1=add((1,mul(X,Y)),(-8/3,Z)); return y1,add((1/a,z1),(-c/a,x1),(-d/a,y1))
def err(f,t):
    n=s=0
    for m,w,v in zip(M,W,f): e=t.get(m,0); n+=(w*(v-e))**2; s+=(w*e)**2
    return math.sqrt(n/s)
best=0.000568; E=[];Pl=[]
for q in r:
    if q[:3]!=["1","2","2"]: continue
    if q[4]=="NaN" or not float(q[4])<=2*best: continue
    v=[float(z) for z in q[8:]]; y=[z*v[-2] for z in v[7+6:23]] if 0 else [z*v[-2] for z in v[13:23]]; h=[z*v[-1] for z in v[23:33]]
    if abs(y[6])<1e-3: E.append((9.,9.,1.));Pl.append((9.,9.));continue
    a,b,c,d=-y[6],28-y[1],-y[4],-y[5]
    t=true(a,b,c,d);E.append((err(y,t[0]),err(h,t[1]),max(8*abs(c),8*abs(d))/abs(a))); t=true(a,b,0,0);Pl.append((err(y,t[0]),err(h,t[1])))
n=len(E);print("starts with near-best fit:",n)
for lim in(.05,.1,.3): print(f"  all coefficients right within {lim:.0%}: with mixing allowed {sum(max(e[:2])<=lim for e in E)} = {100*sum(max(e[:2])<=lim for e in E)/n:.0f}% | size and origin only {sum(max(e)<=lim for e in Pl)} = {100*sum(max(e)<=lim for e in Pl)/n:.0f}%")
s=sorted(max(e[:2]) for e in E);print("  median error with mixing",round(s[n//2],3)); print("  starts whose hidden column is visibly mixed with x or y (mixing > 10% of its own size):",sum(e[2]>.1 for e in E))
