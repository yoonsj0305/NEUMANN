"""Does knowing more cost more? python3 test/known.py <out.json> : the same 24 curves asked of maps that hold ever more, and the same tables asked of stores that hold ever more laws
A plain way for comparison: every known curve fitted to what is seen, one after another"""
import sys,os,json,time,itertools,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]; from relation import *; from bank import Bank,dream
from published import tables,rows
Q=[("exp(-x)-exp(-3x)",(.1,3),lambda x:np.exp(-x)-np.exp(-3*x)),("x/(1+x^2)",(.1,5),lambda x:x/(1+x*x)),("1/(exp(x)-1)",(.2,5),lambda x:1/np.expm1(x)),("log(1+x)",(.1,20),np.log1p),("x exp(-x)",(.1,6),lambda x:x*np.exp(-x)),("tanh x",(.1,3),np.tanh),("sqrt(1+x^2)",(.1,8),lambda x:np.sqrt(1+x*x)),("1/(1+x^2)",(.1,6),lambda x:1/(1+x*x)),("x/(exp(x)-1)",(.2,8),lambda x:x/np.expm1(x)),("1-exp(-x)",(.1,5),lambda x:-np.expm1(-x)),("x^2/(1+x)",(.1,9),lambda x:x*x/(1+x)),("sin x / x",(.2,6),lambda x:np.sin(x)/x),("coth x - 1/x",(.3,8),lambda x:1/np.tanh(x)-1/x),("exp(-1/x)",(.2,6),lambda x:np.exp(-1/x)),("log(x)/x",(1.2,9),lambda x:np.log(x)/x),("sech^2",(.1,3),lambda x:1/np.cosh(x)**2),("sqrt(x)/(1+x)",(.05,20),lambda x:np.sqrt(x)/(1+x)),("x+1/x",(.2,6),lambda x:x+1/x),("x log(1+1/x)",(.1,9),lambda x:x*np.log1p(1/x)),("1/sqrt(1-x^2)",(.05,.95),lambda x:1/np.sqrt(1-x*x)),("exp(-x^2)",(.1,2.2),lambda x:np.exp(-x*x)),("x^2 exp(-x)",(.2,9),lambda x:x*x*np.exp(-x)),("cos x",(.1,5),np.cos),("(1-exp(-x))/x",(.1,9),lambda x:-np.expm1(-x)/x)]
O=dict(curves=[],laws=[]); r=np.random.default_rng(0)
for most in (100,400,1600,6400,20000):
    b=Bank(None); t=time.process_time(); dream(b,levels=1 if most<=100 else 2 if most<=1600 else 3,most=most); t=time.process_time()-t; st=Store(None,0); st.bank=b; hit=0; T=[]; st.recognise(np.linspace(1,2,300),np.linspace(1,2,300)**1.3,1e-9)
    for nm,(lo,hi),f in Q: x=np.exp(r.uniform(np.log(lo),np.log(hi),600)); y=f(x)*2.7+.4; t1=time.process_time(); o=st.recognise(x*3.1,y,1e-11); T.append(time.process_time()-t1); hit+=bool(o)
    one=[]
    for nm,(lo,hi),f in Q[:3]: # one after another
        x=np.exp(r.uniform(np.log(lo),np.log(hi),600)); y=f(x)*2.7+.4; t1=time.process_time(); [fit(x[:120,None]*3.1,y[:120],put(e,"x0 0.3 *")+" 1.0 * 0.0 +",40) for e in b.e[:200]]; one.append((time.process_time()-t1)/min(200,len(b.e))*len(b.e))
    o=dict(curves=len(b.e),made=t,known=hit,of=len(Q),each=float(np.median(T)),one_by_one=float(np.median(one))); O["curves"].append(o); print({k:(round(v,4) if isinstance(v,float) else v) for k,v in o.items()},flush=True)
D=[t for t in tables("dev") if t[0] in("A0","A2","A9","B1","B7","C4","C9","A17")]
for many in (0,30,300,3000): # laws nobody asks for, filed in the same drawers
    st=Store(None,2,T_+"/../knowledge/map.npz")
    for k,nm,v,R,f in D: X,Y=rows(R,f,7); a=understand(X,Y,v.split(),st,sec=20); a["exact"] and remember(a,X,v.split(),st,nm)
    base=[L for l in list(st.laws.values()) for L in l]
    for i in range(many): L=base[i%max(len(base),1)]; k=next(k for k,l in st.laws.items() if any(L is z for z in l)); t_=L["e"].split(); [t_.__setitem__(j,repr(float(t_[j])*float(np.exp(r.normal()*.7)))) for j in where(t_)]; st.laws[k].append(dict(L,e=" ".join(t_),seen=[f"other {i}"],held=1))
    T=[];h=0;w=0
    for k,nm,v,R,f in D: X,Y=rows(R,f,9); U,V=rows(R,f,11); t1=time.process_time(); a=understand(X[:,::-1]*3.,Y*1.7,[f"n{j}" for j in range(X.shape[1])],st,sec=20); T.append(time.process_time()-t1); h+=any("law known" in z[0] for z in a["how"]); w+=nmse(value(U[:,::-1]*3.,a["e"]),V*1.7)<1e-12
    o=dict(laws=sum(len(l) for l in st.laws.values()),cpu=float(np.sum(T)),recalled=h,exact=int(w),of=len(D)); O["laws"].append(o); print(o,flush=True)
json.dump(O,open(sys.argv[1],"w"),indent=0)
