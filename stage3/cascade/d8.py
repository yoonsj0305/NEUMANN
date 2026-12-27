"""development: whole cascades. d8.py <worlds> <arm:grow,...> <seconds>"""
from go import *
pool=machines("h"); random.Random("dev").shuffle(pool); W=[pool[i:i+4] for i in range(0,28,4)]
def report(tag,M,cs,a,g,total,sec=15.,**k):
    R=cascade(cs,a,total,sec,grow=int(g),**k); L.grow_(1); L.set_(3,16,0,20.); z=R[-1]; print(tag,a,"grow" if int(g) else "no growth",[int(x is not None) for x in judge(M)()],"solved",len(done(cs)),z["done"],"lib",z["lib"],"rounds",len(R),"cpu",z["t"],"|",[(r["t"],r["by"],r["score"],sum(r["done"].values()),r.get("dropped",0),r.get("mended",0),r.get("again",0)) for r in R],flush=True); return R
if __name__=="__main__":
    for wi in map(int,sys.argv[1].split(",")):
        w=W[wi]; M=[m for _,m in w]; cs=strict(M,"dev "+w[0][0])
        for a in sys.argv[2].split(","): report(wi,M,cs,*a.split(":"),float(sys.argv[3]))
