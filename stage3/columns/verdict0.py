"""joins the arms. usage: verdict0.py <all.txt> <struct out> <col out>..."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"../neural/form1"))
from later import parse,predict,evidence,nops,nleaf; import phen
def terms(fn,ids): return {int(l.split(" ",1)[0]):(int(l.split(" ",2)[1]),[int(x) for x in l.split(" ",4)[4].split()[:30]]) for l in open(fn) if int(l.split(" ",1)[0]) in ids}
def structural(fn,Y):
    """1 right, -1 wrong, 0 none, 2 silent; the law is run from the shown terms with the problem's own index"""
    S={}
    for l in open(fn):
        a=l.split(); i=int(a[1]); off,y=Y[i]; off=off if abs(off)<=1000 else 1
        if a[8]=="-": S[i]=(0,0,float(a[3])); continue
        t=parse(a[8]); la=int(a[7]); v=list(y[:16]); ok=True
        from later import ev
        for n in range(16,30):
            d=[0]+[v[k]-v[k-1] for k in range(1,len(v))]; w=d if la else v; r=ev(t,{"x":off+n,"r1":w[-1],"r2":w[-2],"r3":w[-3]}) if min(w[-3:])>=0 else None
            if r is None: ok=False; break
            v.append(r+v[-1] if la else r)
        ok=ok and v[16:]==y[16:30]; z=nops(t)*3.585+nleaf(t)*2; S[i]=(1 if ok else -1,2 if evidence(y[:16])-z<-10 else (1 if ok else -1),float(a[3]))
    return S
if __name__=="__main__":
    from sumup import load
    R=[load(f) for f in sys.argv[3:]]; Y=terms(sys.argv[1],set(R[0])); S=structural(sys.argv[2],Y); n=len(S); c=lambda k,v:sum(s[k]==v for s in S.values()); print("structure alone: right %d wrong %d | with the evidence rule right %d wrong %d silent %d | ms %.0f"%(c(0,1),c(0,-1),c(1,1),c(1,-1),c(1,2),1000*sum(s[2] for s in S.values())/n))
    for f,r in zip(sys.argv[3:],R):
        print(f.split("/")[-1].ljust(16),"right where structure is not:",*["%s %d"%(nm,sum(int(r[i][k])==1 and S[i][1]!=1 for i in r)) for nm,k in (("any",2),("not a copy",3),("far",4))],"| structure right, memory not:",sum(S[i][1]==1 and int(r[i][3])!=1 for i in r),"| together (not a copy) %d of %d"%(sum(S[i][1]==1 or int(r[i][3])==1 for i in r),n))
