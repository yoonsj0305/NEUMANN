# recount without shared code: every new answer of the formed tables is rebuilt from the written q and law with a separate evaluator, and compared with the OEIS terms
import json,sys,io,contextlib,ast
buf=io.StringIO()
sys.path.insert(0,".")
with contextlib.redirect_stdout(buf): import c4
def val(t,e):
    if isinstance(t,str): return e[t]
    a=[val(u,e) for u in t[1:]]
    if None in a: return None
    o=t[0]; x=a[0]; y=a[1] if len(a)>1 else None
    return x+1 if o=="inc" else max(x-1,0) if o=="dec" else 2*x if o=="dbl" else x//2 if o=="half" else x*x if o=="sq" else x+y if o=="add" else max(x-y,0) if o=="sub" else x*y if o=="mul" else (x//y if y else None) if o=="div" else (x%y if y else None) if o=="mod" else max(x,y) if o=="max" else min(x,y)
def p(s): return s if s in ("x","r1","r2","r3") else ast.literal_eval(s)
def rebuild(off,y,q,inv,layer,law,nj):
    y=list(y); n0=len(y); far=q.isdigit(); g=lambda i: y[i-int(q)] if far else val(p(q),{"x":off+i,"r1":y[i-1],"r2":y[i-2],"r3":y[i-3]}); s=int(q) if far else 3
    f={"y-q":lambda a,b:a-b,"q-y":lambda a,b:b-a,"y/q":lambda a,b:a//b,"y+q":lambda a,b:a+b}[inv]; w={off+i:f(y[i],g(i)) for i in range(s,n0)}; L=[w]
    for _ in range(layer): v=L[-1]; L.append({n:v[n]-v[n-1] for n in v if n-1 in v})
    for i in range(n0,n0+nj):
        n=off+i; v=L[-1]; z=val(p(law),{"x":n,"r1":v[n-1],"r2":v[n-2],"r3":v[n-3]}); v[n]=z
        for k in range(len(L)-2,-1,-1): z=L[k][n]=L[k][n-1]+z
        b=g(i); y.append({"y-q":b+z,"q-y":b-z,"y/q":b*z,"y+q":z-b}[inv])
    return y[n0:]
ok=n=0
for k in c4.ex:
    for a,q,inv,layer,law in c4.ex[k]:
        _,off,v,_=c4.b8.IT[a]; n+=1; ok+=rebuild(off,v[:16],q,inv,layer,law,14)==v[16:30]
print("rebuilt",n,"equal to the listed terms",ok)
