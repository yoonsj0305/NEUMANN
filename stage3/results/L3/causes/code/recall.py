"""How often does the witness finder miss a term that certainly exists? Known-expressible problems of the used synthetic worlds W and U (their hidden terms are known)."""
import sys,json,random,collections as C; sys.argv=['x']
import ext, multiprocessing as mp
D=ext.D; F=ext.F; T=ext.T
def one(a):
    o,t=a; y=o['fit']+t['judged']; best=None
    ext.text=lambda i:(y,'','',''); r=ext.analyse(o,t['judged']); return t['shortest'],t['k'],r['witness'] and r['witness']['ops'],r['order']
J=[(o,T[g]['problems'][o['id']]) for g in ('W1','W2','W3','U1','U2') for o in F[g]['eval'][:100]]
with mp.Pool(1) as p: R=p.map(one,J)
c=C.Counter(); w=C.Counter()
for s,k,x,_ in R: c[s]+=1; w[s]+=x is not None
print('synthetic, term certainly exists: witness found by shortest size',{s:f'{w[s]}/{c[s]}' for s in sorted(c)})
