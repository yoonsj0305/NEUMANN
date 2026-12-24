"""answers of every arm from one record. An answer is right when terms 24..37 (14 terms no arm has seen) are all as told"""
import sys,json; from obs import *
tup=lambda t:t if isinstance(t,str) else tuple(tup(x) for x in t)
lw=lambda l:None if l is None else (tup(l[0]),l[1])
def res(law,v,Y): return 1 if told(law,v,Y[0])==Y[1][FIRST:LAST] else -1
def fixed(r,Y,rule=True):
    """16 terms given, no asking. 1 right, -1 wrong, 0 no law, 2 silent"""
    l=lw(r["law"])
    if not l: return 0
    return 2 if rule and not enough(Y[1][:16],l[0]) else res(l,Y[1][:16],Y)
def asking(r,Y,k,cont=True,early=False):
    """at most k asked terms. A law answers when the evidence rule is met after m right predictions in a row (early) or when all k are used up. -> result, terms asked, number of laws refuted, cpu"""
    if "ask" not in r: return 0,0,0,r["cpu"]
    seen=16; n=0
    for law,upto,what in r["ask"]["trace"]:
        l=lw(law)
        if what=="fails on an earlier term": return 0,seen-16,n,r["ask"]["cpu"]
        if what=="refuted" and upto<=16+k: seen=upto; n+=1; 
        else: return res(l,Y[1][:16+k],Y),k,n,r["ask"]["cpu"]
        if not cont: return 0,seen-16,n,r["cpu"]
    return 0,seen-16,n,r["ask"]["cpu"]
if __name__=="__main__":
    import collections; A,ids,rec=sys.argv[1:4]; Y=problems(A,ids); R={int(k):v for k,v in json.load(open(rec)).items()}; n=len(R)
    c=lambda f:collections.Counter(f(R[i],Y[i]) for i in R); a=c(fixed); b=c(lambda r,y:fixed(r,y,False)); print(n,"fixed, evidence rule",dict(a),"| no rule",dict(b),"cpu",round(sum(r["cpu"] for r in R.values())))
    for k in (0,1,2,3,4,5,6,8):
        for ct in (False,True):
            q=[asking(R[i],Y[i],k,ct) for i in R]; z=collections.Counter(x[0] for x in q); print("ask up to",k,"search again" if ct else "stop when refuted","right",z[1],"wrong",z[-1],"| terms asked",sum(x[1] for x in q),"| right after a refuted law",sum(x[0]==1 and x[2]>0 for x in q),"| cpu",round(sum(x[3] for x in q)))
    print(collections.Counter(r["ask"]["end"] for r in R.values() if "ask" in r))
