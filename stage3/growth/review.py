"""Numbers for the review of GROWTH_CONTRACT.md v0.1. Counting on the published list already read, and arithmetic. No gate is run. python3 review.py > review.txt"""
import sys,random,itertools; sys.argv=["x"]; src=open("far.py").read(); exec(src[:src.rindex('if __name__=="__main__"')])
import contextlib,io,collections
ns={}; sys.argv=["x","/tmp/dysts_src"]
with contextlib.redirect_stdout(io.StringIO()): exec(open("../families/recount.py").read().split('print("a line')[0],ns)
W=[(n,[frozenset(p) for p in r]) for _,n,r in ns["S"]]; m=len(W)
def dist(a,b):
    """terms by which two whole systems differ, best renaming of variables"""
    if a[0]!=b[0]: return 99
    n=a[0]; return min(sum(len(frozenset(tuple(t[q[j]] for j in range(n)) for t in a[1][q[i]])^b[1][i]) for i in range(n)) for q in itertools.permutations(range(n))) if n<=4 else 99
G=[[dist(W[i],W[j]) if i<j else 0 for j in range(m)] for i in range(m)]; d=lambda i,j:G[min(i,j)][max(i,j)]
D=corpora()["dynamics"]; T=[[terms(t) for t in u] for u in D]; r=random.Random(0)
print("1. sealed systems left by the contract's rule (whole system the same or one term different is taken out), on the list we know:")
for L in(40,60,80):
    a=[];b=[];c=[]
    for _ in range(300):
        s=set(r.sample(range(m),L)); J=[j for j in range(m) if j not in s]; k=[j for j in J if min(d(i,j) for i in s)>1]; P=[x for i in s for x in T[i]]; new=[j for j in k if any(len(x)>=3 and all(len(x^y)>1 for y in P) for x in T[j])]; a.append(len(k)/len(J)); b.append(len(new)/max(1,len(k))); c.append(sum(len(x)>=3 and all(len(x^y)>1 for y in P) for j in k for x in T[j])/max(1,len(k)))
    print(f"   learning {L}: share of judged systems left {100*sum(a)/300:.0f}% | of those, holding at least one NEW law (3 or more terms, 2 or more away from every known line) {100*sum(b)/300:.0f}% | new laws per judged system {sum(c)/300:.2f}")
print("   at most 47 + 20 = 67 systems can be sealed (half of 95 and half of 40); 60 are asked for, so at least 90% must be left")
print("2. what the budgets buy")
ev=4*(3+3*23)*20*300; ms=ev/2.5e9*1e3; it=11*200*150000
print(f"   one gradient of a 3-variable model with 23 unknowns over 300 steps: about {ev/1e6:.1f} million operations, {ms:.1f} ms at 2.5 billion a second [estimate]; HDI as published, 11 x 200 starts x 150,000 steps: {it*ms/3.6e6:.0f} CPU hours for one data set")
g1=30*2*2; print(f"   gate 1: {g1} tasks, half of them failing and given 8 times more: {g1*1+g1/2*8:.0f} budgets in at most 9 h = {9*3600/(g1+g1/2*8):.0f} CPU s a budget")
ev=(1+3*4*5)*120; le=80*5*4; print(f"   main test: {ev} judged runs + {le} learning runs in 37 h = {37*3600/(ev+le):.0f} CPU s each, with no repetition; with 5 repetitions {37*3600/(5*ev+le):.1f} s")
