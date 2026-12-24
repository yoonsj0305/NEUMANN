"""Before any contract: what can be shown with the systems there are? Arithmetic on an assumed solver, nothing measured. python3 power.py > power.txt
Assumed: a hidden-variable method starts again and again; each start succeeds with a chance p that differs from system to system (10^-0.5 .. 10^-3, even in the logarithm). A principle worth b bits makes p 2^b times larger on average,
unevenly: only a part 'share' of the systems is touched, those by b/share bits. Cost = starts until the first success, stopped at the cap; repeated with 'rep' independent streams of starts."""
import random,math
def geo(r,p,cap): return min(cap,1+int(math.log(1-r.random())/math.log(1-p))) if p<1 else 1
def trial(r,n,b,rep,cap,share):
    x=[]; s0=s1=0
    for _ in range(n):
        p=10**r.uniform(-3,-.5); q=min(.9,p*2**(b/share)) if r.random()<share else p
        a=[geo(r,p,cap) for _ in range(rep)]; c=[geo(r,q,cap) for _ in range(rep)]; x.append(sum(map(math.log2,a))/rep-sum(map(math.log2,c))/rep); s0+=a[0]<cap; s1+=c[0]<cap
    m=sum(x)/n; v=sum((z-m)**2 for z in x)/(n-1); return m,m-1.96*math.sqrt(v/n)>0,(s1-s0)/n
if __name__=="__main__":
    r=random.Random(0); B=1500
    for b in(1.3,1.8):
        print(f"principles worth {b} bits, cap 200 starts: rise in the share solved, and chance that a paired comparison of cost shows it")
        for share in(1.,.5):
            for n in(15,28,40,60): print(f"   touched {int(100*share)}% of systems, judged {n}:",*[(lambda z:f"streams {rep}: {100*sum(q[1] for q in z)/B:.0f}%")([trial(r,n,b,rep,200,share) for _ in range(B)]) for rep in(1,5,10)],"| solved %+.0f%%p"%(100*sum(trial(r,n,b,1,200,share)[2] for _ in range(B))/B))
    print("removing one principle: how often does a principle that does NOTHING look as if it mattered (cost at least 2 times)?")
    for rep in(1,5,10,20,40):
        h=0
        for _ in range(4000):
            p=10**r.uniform(-3,-.5); a=sum(geo(r,p,200) for _ in range(rep)); c=sum(geo(r,p,200) for _ in range(rep)); h+=c>=2*a
        print(f"   streams {rep}: {100*h/4000:.1f}%")
