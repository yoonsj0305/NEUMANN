"""the whole of OEIS as one table: number, offset, keywords, terms (values above 1e15 end a sequence). load.py <seq folder> <out>"""
import sys,os
from multiprocessing import Pool
S=sys.argv[1]
def one(d):
    out=[]
    for f in sorted(os.listdir(f"{S}/{d}")):
        if not f.endswith(".seq"): continue
        t="";o="0";k="";nm=""
        for l in open(f"{S}/{d}/{f}",encoding="utf-8",errors="replace"):
            c=l[:2]
            if c in("%S","%T","%U"): t+=l.split(" ",2)[2].strip() if l.count(" ")>1 else ""
            elif c=="%O": o=l.split(" ",2)[2].split(",")[0].strip()
            elif c=="%K": k=l.split(" ",2)[2].strip()
            elif c=="%N": nm=l.split(" ",2)[2].strip()
        v=[]
        for x in t.split(","):
            x=x.strip()
            if not x: continue
            x=int(x)
            if abs(x)>10**15: break
            v.append(x)
        out.append((int(f[1:7]),o,k,v,nm))
    return out
if __name__=="__main__":
    n=0
    with Pool(2) as p, open(sys.argv[2],"w") as g, open(sys.argv[2]+".names","w") as h:
        for R in p.imap(one,sorted(os.listdir(S))):
            for a,o,k,v,nm in R: g.write(f"{a} {o} {k or '-'} {len(v)} "+" ".join(map(str,v))+"\n"); h.write(f"{a}\t{nm}\n"); n+=1
    print(n)
