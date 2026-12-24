"""How many systems are left to judge on, when learning and judging systems may share no structure? Counted on the published list; nothing is run. python3 split.py > split.txt
Three meanings of "share", from loose to strict, for a judged system against every learning system:
 copy  : the whole system has the same shape                         line : one of its lines with 3 or more terms is the same
 near  : such a line is the same or differs by one term              (short lines of 1-2 terms are shared by nearly all systems and are not counted as knowledge)
And the size of effect that many judged systems can show."""
import sys,random,math; sys.argv=["x"]; src=open("far.py").read(); exec(src[:src.rindex('if __name__=="__main__"')])
D=corpora()["dynamics"]; m=len(D); T=[[terms(t) for t in u] for u in D]
REL={"copy":lambda a,b:sorted(map(sorted,a))==sorted(map(sorted,b)),"line":lambda a,b:any(len(x)>=3 and x==y for x in a for y in b),"near":lambda a,b:any(len(x)>=3 and len(x^y)<=1 for x in a for y in b)}
E={k:[[i!=j and (f(T[i],T[j]) or f(T[j],T[i])) for j in range(m)] for i in range(m)] for k,f in REL.items()}
def best(k,L,tries=300):
    """learning systems L, judged systems as many as can be: start anywhere, always add the learning system that spoils the fewest judged ones"""
    b=0; r=random.Random(0); X=E[k]
    for _ in range(tries):
        lr={r.randrange(m)}; bad={j for j in range(m) if any(X[i][j] for i in lr)}
        while len(lr)<L:
            c=[(len({j for j in range(m) if X[i][j]}-bad-lr)+(i not in bad)*1,r.random(),i) for i in range(m) if i not in lr]; i=min(c)[2]; lr.add(i); bad|={j for j in range(m) if X[i][j]}
        b=max(b,m-len(lr|bad))
    return b
def rnd(k,L): r=random.Random(1); s=[]; X=E[k]; 
def rand(k,L):
    r=random.Random(1); s=[]
    for _ in range(300): lr=set(r.sample(range(m),L)); s.append(sum(j not in lr and not any(E[k][i][j] for i in lr) for j in range(m)))
    return sum(s)/len(s)
print("systems",m,"| systems sharing with at least one other:",{k:sum(any(r) for r in E[k]) for k in E})
for L in(20,40,60): print(f"learning systems {L}: judged systems left, drawn at random / picked to leave the most:",{k:f"{rand(k,L):.0f} / {best(k,L)}" for k in E})
def power(n,p,d,B=4000,rho=.6):
    """share of experiments that would show it: paired solve rates p and p+d on n systems, 95% lower end above 0"""
    r=random.Random(2); h=0
    for _ in range(B):
        x=[]
        for _ in range(n):
            u=r.random(); a=u<p; b=(u if r.random()<rho else r.random())<p+d; x.append(b-a)
        q=sum(x)/n; v=sum((z-q)**2 for z in x)/(n-1); h+=q-1.96*math.sqrt(v/n)>0
    return h/B
print("chance of showing a true gain in the share solved (base 50%, paired):"); 
for n in(20,30,40,60,100): print("   judged",n,{f"+{int(100*d)}%p":f"{100*power(n,.5,d):.0f}%" for d in(.1,.15,.2,.3)})
