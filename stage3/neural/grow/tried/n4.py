import sys,os; sys.path.insert(0,os.getcwd())
from engine import *; from cell import used; from symb import Former as FS; from learn import Former as FL
w=used(4); give([]); g=Grow(w,1e9,FS(),None); I=[0,1,2,4,5,6,8,10]; T=[g.table(g.ids[i]) for i in I]
for i,t in zip(I,T): print(i,"one?",ok_table(t),"S.one",g.S.one(t) is not None,"S.quick",g.S.quick(g.ids[i],t) is not None)
for kind,a in (("N",(350,8,4,120)),("N",(900,8,8,150))):
    t0=time.process_time(); f=FL(kind,*a); R=f([[z for z in t if len(z[1])<=10] for t in T]); print(kind,a,round(time.process_time()-t0,1))
    for i,t,(r,near) in zip(I,T,R): print("  ",i,"near",round(near,3),r and (r.size(),r.parts()), r and all(r(x)==y for x,y in t))
