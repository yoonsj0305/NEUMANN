"""development: single steps. operations before k are given; is some further hidden operation formed from the heap?"""
from go import *
pool=machines("h"); random.Random("dev").shuffle(pool); W=[pool[i:i+4] for i in range(0,28,4)]; A=[a.split(":") for a in sys.argv[2].split(",")]; T={}
for wi in map(int,sys.argv[1].split(",")):
    w=W[wi]; M=[m for _,m in w]; cs=strict(M,"dev "+w[0][0],n=int(sys.argv[3]) if len(sys.argv)>3 else 48)
    for k in range(4):
        L.clear_(); L.grow_(1); L.set_(3,16,0,30.); [L.add_(3,flat(c["x"],c["y"])) for c in cs]; [L.give_(ct.byref(m.c)) for m in M[:k]]; dm=(ct.c_int*2)(); op=L.again_(1,0.,dm)
        if L.nform_()<k: print(wi,k,"given ones withdrawn",dm[0]); 
        line=[]
        for a,sec,j in A:
            z=[]
            for sd in(1,2):
                r=rnd(a,float(sec),sd,one=float(j)); ok=False
                if r["score"]>30: L.accept_(); ok=any(sayable(m) for m in M[k:]) ; L.forget_(L.nform_()-1)
                z.append((int(ok),r["score"],r["cpu"])); T.setdefault((a,sec,j),[]).append((int(ok),int(r["score"]>30),r["cpu"]))
            line.append(f"{a}{sec}/{j}: {z}")
        print(wi,"step",k,"open",op,"|"," | ".join(line),flush=True)
for a,v in T.items(): print(a,"formed",sum(z[0] for z in v),"accepted",sum(z[1] for z in v),"of",len(v),"cpu",round(sum(z[2] for z in v),1))
