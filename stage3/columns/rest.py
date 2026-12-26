"""after the verdict, no new problems: where do the sealed problems stop? rest.py <all.txt> <seq folder> <run folder>
Every problem goes to the first line that fits: law found by structure / answered from an observed column / too little evidence in 16 terms / the human definition ties it to an earlier
column by a way of reading that the store does not have (which one is written) / a new object: nothing earlier is named"""
import sys,re,collections,json; from verdict0 import *; from sumup import load
A,SEQ,D=sys.argv[1:4]; M=load(D+"/k0.out"); Y=terms(A,set(M)); S=structural(D+"/s.out",Y); N=dict((int(l.split("\t")[0]),l.rstrip("\n").split("\t",1)[1]) for l in open(A+".names",errors="replace"))
def text(i):
    a=f"A{i:06d}"; F=[];K=""
    for l in open(f"{SEQ}/{a[:4]}/{a}.seq",encoding="utf-8",errors="replace"):
        if l[:2] in ("%F","%N"): F.append(l.split(" ",2)[2].strip())
        if l[:2]=="%K": K=l.split(" ",2)[2].strip()
    return F,K
def reading(F,K,i):
    """how the human definition reads an earlier column: the first formula line that names one"""
    pat=[("2-D object (triangle, array)",r"T\(n, ?k\)|[Tt]riangle|[Aa]rray|[Aa]ntidiagonal"),("fold over the column (sum, product, convolution)",r"Sum_|Product_|[Cc]onvolution|[Pp]artial (sums|products)|Sum of|Euler transform|M[oö]bius|Dirichlet"),("search or selection by a predicate",r"such that|[Nn]umbers (n|k|m|that|whose|with)|[Pp]ositions|[Ss]mallest|[Ll]east|[Ll]argest|[Cc]omplement|[Ii]ntersection|[Rr]ecords|[Pp]rimes (p|of|that|with|in|such)"),("composition (a column read at an address given by a column)",r"A\d{6}\([^()]*A\d{6}\("),("generating function",r"G\.f|E\.g\.f|g\.f\.|[Ee]xpansion")]
    for l in F:
        R=[int(x[1:]) for x in re.findall(r"A\d{6}",l)]; R=[x for x in R if x<i]
        if R and (re.search(r"a\(n\)|a\(n\+|T\(n",l) or l==F[0]):
            for nm,p in pat:
                if re.search(p,l): return nm,R
            return ("two or more columns, or a longer formula" if len(set(R))>1 or True else ""),R
    return None,[]
C=collections.Counter(); ex=collections.defaultdict(list); T=collections.Counter(); W=collections.Counter(); per={}
for i in sorted(M):
    r=int(M[i][2]); y=Y[i][1]; F,K=text(i)
    if S[i][1]==1: k="1 law found by structure"
    elif int(M[i][3])==1: k="2 answered from an observed column"
    elif r==1: k="2b a copy of an observed column"
    elif evidence(y[:16])<40: k="3 too little evidence in 16 terms (< 40 bits)"
    else:
        nm,R=reading(F,K,i); k="4 tied to an earlier column by: "+nm if nm else "5 new object: no earlier column in the definition"
        if not nm: T["triangle or array" if re.search("tabl|tabf",K) else "digits of a real number" if "cons" in K else "count of arrays or patterns" if re.search(r"[Nn]umber of",N.get(i,"")) else "numbers or primes with a property" if re.search(r"such that|[Nn]umbers|[Pp]rimes",N.get(i,"")) else "depends on written digits" if "base" in K else "expansion of a series" if re.search("xpansion|G\\.f",N.get(i,"")) else "formula a(n) = ..." if re.search(r"a\(n\) ?=|a\(0\)|a\(1\)",N.get(i,"")) else "other"]+=1
    C[k]+=1; per[i]=k; ex[k].append(i); W[k]+=S[i][1]==-1
n=len(M)
for k in sorted(C): print(f"{100*C[k]/n:5.1f}%  {C[k]:5d}  {k}   e.g. "+" ; ".join(f"A{i:06d} {N.get(i,'')[:60]}" for i in ex[k][:2]))
print("inside 5:",T.most_common()); json.dump(per,open(D+"/rest.json","w"))
