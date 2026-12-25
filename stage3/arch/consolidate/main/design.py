"""How often each criterion would be passed, 12 worlds. Drawn from the five measured (K, L) pairs or from made-up cases; no engine run."""
import json,os,random,math
D=os.path.dirname(os.path.abspath(__file__))+"/../dev/run"; R={(a,w):json.load(open(f"{D}/{a}_w{w}.json")) for a in "KL" for w in range(1,6)}; P=[(R["K",w]["cpu"],R["L",w]["cpu"]) for w in range(1,6)]; rnd=random.Random(11)
CHK=sum(P[i][0]+P[i][1] for i in(0,1,4))+sum(h["cpu"] for a in "KL" for h in R[a,4]["hist"][:3]); print("meter check on worlds 1, 2, 5 and three cycles of world 4:",round(CHK),"s; five worlds, both arms, mean",round(sum(k+l for k,l in P)/5),"s each")
for over in(1.0,1.15,1.3):
    done=[]
    for _ in range(20000):
        t=CHK*over; n=0
        for k,l in rnd.choices(P,k=12):
            t+=(k+l)*over
            if t>7000: break
            n+=1
        done.append(n)
    print("counting overhead x",over,"| all 12 finish %.0f%%, at least 10 %.0f%%, at least 8 %.0f%%"%tuple(100*sum(d>=m for d in done)/len(done) for m in(12,10,8)))
def crit(t,B=400):
    n=len(t); rt=lambda s:sum(b for _,b in s)/sum(a for a,_ in s); up=sorted(rt([rnd.choice(t) for _ in t]) for _ in range(B))[int(.975*B)-1]; big=max(range(n),key=lambda i:t[i][0]-t[i][1])
    return up<.9,rt([v for i,v in enumerate(t) if i!=big])<.9,sum(b<a for a,b in t)>=math.ceil(2*n/3)
K=[k for k,_ in P]; nz=lambda s:math.exp(rnd.gauss(0,s))
CASES={"like the five worlds":lambda n:[(k,l*nz(.1)) for k,l in rnd.choices(P,k=n)],"every world x0.8":lambda n:[(k,.8*k*nz(.15)) for k in rnd.choices(K,k=n)],"no effect":lambda n:[(k,k*nz(.3)) for k in rnd.choices(K,k=n)],"only the dearest world gains (x0.27), the rest x1.05":lambda n:(lambda q:[(k,k*(.27 if i==q.index(max(q)) else 1.05)*nz(.1)) for i,k in enumerate(q)])(rnd.choices(K,k=n))}
for n in(10,12):
    for c,f in CASES.items():
        x=[crit(f(n)) for _ in range(1000)]; print(n,c,"| total %.0f%%  without the biggest saver %.0f%%  two thirds of worlds cheaper %.0f%% | all %.0f%%"%(*[sum(v[i] for v in x)/10 for i in range(3)],sum(all(v) for v in x)/10))
