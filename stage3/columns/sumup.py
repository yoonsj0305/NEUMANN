import sys
def load(fn): return {int(l.split()[0]):l.split() for l in open(fn)}
if __name__=="__main__":
    for fn in sys.argv[1:]:
        R=load(fn); n=len(R); f=lambda k,v:sum(int(r[k])==v for r in R.values()); print(fn.split("/")[-1].ljust(16),"n",n,"| any %d/%d"%(f(2,1),f(2,-1)),"| not a copy %d/%d"%(f(3,1),f(3,-1)),"| not a copy, far %d/%d"%(f(4,1),f(4,-1)),"(right/wrong) | ms %.2f"%(1000*sum(float(r[5]) for r in R.values())/n))
