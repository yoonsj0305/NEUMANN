"""after the verdict, not part of it. post.py <all.txt> <run folder>"""
import sys,json,collections; from score import *
A,D=sys.argv[1:3]; Y=problems(A,D+"/ids"); R={int(k):v for k,v in json.load(open(D+"/s1.json")).items()}
def path(r,Yi,k):
    """the law that answers after at most k asked terms, and how many were refuted before it"""
    n=0
    for law,upto,what in r.get("ask",{}).get("trace",[]):
        if what=="fails on an earlier term": return None,n
        if what=="refuted" and upto<=16+k: n+=1; continue
        return lw(law),n
    return None,n
for k in (0,2,4,8):
    c=collections.Counter(); d=collections.Counter()
    for i in R:
        l,n=path(R[i],Y[i],k)
        if not l: continue
        v=Y[i][1][:16+k]; s=res(l,v,Y[i]); c[s]+=1; d[(s,"first law" if n==0 else "later law")]+=1
        if enough(v,l[0]): c[(s,"with evidence rule")]+=1
    print("asked",k,"| right",c[1],"wrong",c[-1],"| evidence rule on all terms seen as well: right",c[(1,"with evidence rule")],"wrong",c[(-1,"with evidence rule")],"| wrong from the first law",d[(-1,"first law")],"from a law found after a refutation",d[(-1,"later law")],"| right from later laws",d[(1,"later law")])
# laws kept through every asked term and still wrong later: how far do they hold?
h=collections.Counter()
for i in R:
    l,n=path(R[i],Y[i],8)
    if l and res(l,Y[i][1][:24],Y[i])==-1: t=told(l,Y[i][1][:24],Y[i][0]); g=Y[i][1][24:38]; h[next((j for j in range(14) if t is None or t[j]!=g[j]),14)]+=1
print("kept through 8 asked terms, wrong: right terms before the first mistake",sorted(h.items()))
