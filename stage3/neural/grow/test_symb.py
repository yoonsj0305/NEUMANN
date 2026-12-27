from symb import *; import random,time
s=Former(); t=time.process_time(); print("one-fact rules",s.shelf(),round(time.process_time()-t,2),"s"); X=s.X; r=random.Random(2); LONG=[tuple(r.randrange(4) for _ in range(n)) for n in [12]*30+[40]*10]
for i in range(0,s.nr,97):
    q=s.small(i); row=np.empty(WW,np.int32); L.rulerow(i,P(row)); assert [q(x) for x in X]==[val(int(k)) for k in row],i
print("small rules agree")
F=[("sort",("sort","x")),("inc",("inc","x")),("d+s",("dedup",("sort","x"))),("rot",("rotl","x")),("isd",("inc",("sort",("dedup","x")))),("tt",("tail",("tail","x"))),("rr",("rotl",("rev","x")))]
for n,p in F:
    T=[(x,G.run(p,x,[])) for x in X]; row=I32([vid(y) for _,y in T]); t=time.process_time(); q=s.quick(row,T); a=time.process_time()-t; t=time.process_time(); z=s.one(T); b=time.process_time()-t; print(n,"quick",q is not None and all(q(x)==G.run(p,x,[]) for x in LONG),round(a*1000,2),"ms | full",z is not None and all(z(x)==G.run(p,x,[]) for x in LONG),round(b*1000),"ms")
for p in(("cat",("dedup","x"),("sort",("tail","x"))),("il",("inc","x"),("rev",("evens","x"))),("cat",("rev",("odds","x")),("sort","x"))):
    row=I32([vid(G.run(p,x,[])) for x in X]); t=time.process_time(); o=np.empty(3*5000,np.int32); R=np.empty((5000,WW),np.int32); n=L.halves(P(row),P(o),P(R),5000); h=sum(L.rulehit(P(I32(R[k])))>=0 for k in range(n)); print(p,"half explanations",n,"whose rest is a small rule",h,round((time.process_time()-t)*1000),"ms")
# materials taken from a rule the search cannot write
q=Rule(1,0,[0],np.ones((1,256),bool),0,np.ones(4096),ST&255,(lambda I,J:((I>>4&1)==1)&((J>>4&1)==1)&False|((I>>4&1)<(J>>4&1))&False|((I>>4&1)==1)&False)(*np.divmod(PAIR,256)),range(4))
I_,J_=np.divmod(PAIR,256); q.ord=((I_>>4&1)==0).astype(np.uint8); q._c=None; print("moves",[(x,q(x)) for x in((0,1,2,3),(3,2,1))]); f=lambda x:G.run(("rev",("rotl",("rotl","x"))) ,x,[]); 
