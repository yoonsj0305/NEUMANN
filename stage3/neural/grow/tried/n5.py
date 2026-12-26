import sys,os; sys.path.insert(0,os.getcwd())
from engine import *; from cell import used; from learn import Former as FL, harden, writing
w=used(4); give([]); g=Grow(w,1e9,None,None); I=[0,4]; T=[[z for z in g.table(g.ids[i]) if len(z[1])<=10] for i in I]
t=w.tasks[4]; print({k:(len(v),max(len(a) for a,_ in v)) for k,v in t.items()})
from symb import Former as FS; S=FS(); print('S alone',[S.one(t) is not None for t in T]); f=FL("N",350,8,4,120)
FE=[S.feasible(t) for t in T]; print('feasible orders',FE); OD=[(lambda x,o=o[0]:S.orders(x)[o]) if o else None for o in FE]
for rep in range(4):
    t1=time.process_time(); R=f([T[k%2] for k in range(8)],[OD[k%2] for k in range(8)]); print('cpu',round(time.process_time()-t1,1),[round(n,2) for _,n in R])
    for k,(r,near) in enumerate(R):
        def h2(r): G.UNARY['T0']=r; t0=w.tasks[i]; v=[G.safe(('T0','x'),x,[])==y for z in('train','valid','test') for x,y in t0[z]]; return f'{sum(v)}/{len(v)}'
        raw=harden(f.pick(k),"N",writing(T[k%2])); i=I[k%2]
        def h(r): G.UNARY["T0"]=r; v=[G.safe(("T0","x"),x,[])==y for z in("train","valid","test") for x,y in t0[z]]; return f"{sum(v)}/{len(v)}"
        t0=w.tasks[i]
        t2=time.process_time(); z=S.borrow(T[k%2],raw); t2=time.process_time()-t2
        if z is not None: print('   BORROWED',rep,i,'near',round(near,2),h2(z),z.size(),z.parts()['relations'],round(t2,3))
        if near>.97: print(rep,i,"near",round(near,3),"raw long",h(raw),"shrunk",r and h(r),r and r.size(), r and r.parts()["relations"])
