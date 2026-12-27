"""development: 1) nothing is shared: what score does chance reach? 2) the arms on the other development worlds"""
from go import *
import struct
def randmach(r):
    while True:
        kf,kb=r.choice([(1,2),(2,1),(3,1),(1,3),(2,2)]); b=bytearray(MSZ); struct.pack_into("iii",b,0,kf,kb,0); o=12
        for h in range(16):
            for a in range(4): b[o+h*4+a]=r.randrange(kf) if h<kf else 255
        o+=64
        for h in range(8):
            for a in range(4): b[o+h*4+a]=r.randrange(kb) if h<kb else 255
        o+=32
        for i in range(16*8*4): b[o+i]=3
        for h in range(kf):
            for k in range(kb):
                for a in range(4):
                    i=(h*8+k)*4+a; l=r.choices((0,1,2),(.25,.5,.25))[0]; b[o+i]=l
                    for c in range(l): b[o+512+2*i+c]=a if r.random()<.5 else r.randrange(4)
        m=Mc(bytes(b)); X=[lst(r,3,9) for _ in range(30)]
        if len({m(x) for x in X})>20 and L.plain_(30,flat(X,[m(x) for x in X]))<0: return m
if sys.argv[1]=="none":
    r=random.Random("unshared"+sys.argv[2]); cs=[case(r,[randmach(r)],[0],3) for _ in range(96)]
    for a in("net","few"): print(a,[(z["score"],z["by"]) for z in cascade(cs,a,60,15,acc=1e9,miss=9)],flush=True)
else:
    pool=machines("h"); random.Random("dev").shuffle(pool); W=[pool[i:i+4] for i in range(0,28,4)]
    for wi in map(int,sys.argv[2].split(",")):
        w=W[wi]; M=[m for _,m in w]; cs=strict(M,"dev "+w[0][0])
        for a,g in[tuple((z.split(":")+["1"])[:2]) for z in sys.argv[3].split(",")]:
            R=cascade(cs,a,120,20,grow=int(g)); L.grow_(1); z=R[-1]; print(wi,a,"grow" if g=="1" else "no growth",[int(x is not None) for x in judge(M)()],"solved",len(done(cs)),z["done"],"lib",z["lib"],"rounds",len(R),"cpu",z["t"],"| when",[(r["t"],sum(r["done"].values())) for r in R],flush=True)
