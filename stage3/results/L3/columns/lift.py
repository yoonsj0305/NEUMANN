"""Used data only. From three solved laws joined by one relation, build the table G(m,n) (relation applied again and again, first cells linear in m) and ask which other problems are a row m>=4, a diagonal G(n+c, n+d) or a sum over m of it."""
import json,collections,sys
from chains import F,ev
import io
ch=json.load(__import__('gzip').open('chains.json.gz','rt')); rel=json.load(__import__('gzip').open('rel.json.gz','rt')); allsol=set().union(*[set(rel[s]['solved']) for s in rel])
idx=collections.defaultdict(list)
for a,(o,v,s) in F.items(): idx[tuple(v[4:12])].append(a)
found=collections.defaultdict(set); fam=0; seen=set()
for s,name,a,b,c in ch:
    k=(name,a,b,c)
    if k in seen: continue
    seen.add(k)
    # common index range
    lo=max(F[z][0] for z in (a,b,c)); rows=[[F[z][1][n-F[z][0]] for n in range(lo,F[z][0]+30)] for z in (a,b,c)]; L=min(map(len,rows)); rows=[r[:L] for r in rows]
    base=lambda m,j: rows[0][j]+(m-1)*(rows[1][j]-rows[0][j])
    if any(base(3,j)!=rows[2][j] for j in range(3)): continue
    fam+=1; G={1:rows[0],2:rows[1],3:rows[2]}; ok=True
    for m in range(4,34):
        r=[base(m,j) for j in range(3)]
        if min(r)<0: break
        for j in range(3,L):
            v=ev(name,{'x':lo+j,'r1':r[j-1],'r2':r[j-2],'r3':r[j-3],'z':G[m-1][j]})
            if v is None or v>10**30: break
            r.append(v)
        if len(r)<L: r+= [None]*(L-len(r))
        G[m]=r
    cand={}
    for m in G:
        if m>3: cand['row',m]=G[m]
    M=max(G)
    for c0 in range(1,5):
        for d0 in range(0,4): cand['diagonal',c0,d0]=[G[n+c0][n+d0] if n+c0<=M and n+d0<L else None for n in range(L)]
    for c0 in (1,2,3):
        run=[]; 
        for n in range(L): run.append(sum(G[m][n] for m in range(1,min(n+c0,M)+1)) if n+c0<=M and all(G[m][n] is not None for m in range(1,n+c0+1)) else None)
        cand['sum over m',c0]=run
        cand['antidiagonal sum',c0]=[sum(G[m][n-m+1] for m in range(1,n+2)) if n+1<=M and all(G[m][n-m+1] is not None for m in range(1,n+2)) else None for n in range(L)]
    for q,v in cand.items():
        for sh in range(0,8):
            key=tuple(v[sh:sh+8])
            if None in key or len(key)<8 or len(set(key))<3: continue
            for z in idx.get(key,()):
                if z in (a,b,c): continue
                w=F[z][1]; n=min(26,sum(1 for x in v[sh:] if x is not None)); 
                if all(v[sh+i]==w[4+i] for i in range(min(n,len(v)-sh)) if v[sh+i] is not None): found[z].add((q,name))
print('families whose first cells are linear in m',fam,'problems matched',len(found),'not solved by C-4 or RESET at any budget',[ (z,sorted(found[z],key=str)[:2]) for z in found if z not in allsol][:20])
print(collections.Counter(q[0][0] for z in found for q in found[z]))
