"""symbolic formation from the learner's own solutions: symb.py <learn problems> <solutions run file> <out folder form> <out folder stitch>"""
import sys,os,time; from ns_score import *; import abs_lang as L
sx=lambda t:t if isinstance(t,str) else t[0]+"("+",".join(sx(c) for c in t[1:])+")"
def sols(P,fn,g):
    S=[]
    for l in open(fn):
        a=l.split()
        if a[0]!=g or a[8]=="-": continue
        p=P[a[1]]; v=p["v"][:16]; la=int(a[7])
        if la: v=[0]+[v[i]-v[i-1] for i in range(1,16)]
        s=3+la; base={"x":[p["off"]+i for i in range(s,16)],**{f"r{k}":[v[i-k] for i in range(s,16)] for k in (1,2,3)}}
        S.append(L.Solution(parse(a[8]),base))
    return S
if __name__=="__main__":
    P=truth(sys.argv[1]); G=sorted({p["g"] for p in P.values()})
    for d in sys.argv[3:5]: os.makedirs(d,exist_ok=True)
    for g in G:
        t=time.process_time(); S=sols(P,sys.argv[2],g); A=L.form(S); t1=time.process_time(); B=L.stitch(S,8,True); t2=time.process_time()
        for d,X in ((sys.argv[3],A),(sys.argv[4],B)): open(f"{d}/{g}.txt","w").write("".join(sx(c["body"])+"\n" for c in X.c))
        print(g,len(S),"form %.0f s"%(t1-t),[sx(c["body"]) for c in A.c],"stitch %.1f s"%(t2-t1),[sx(c["body"]) for c in B.c],flush=True)
