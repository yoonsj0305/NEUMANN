"""Positive control: 36 questions put together from laws of the 50 development tasks, on their real inputs. A third each: a condition with two branches, one law after another, two laws side by side. python3 made.py > run/made.txt"""
import json,random; from ledger import *; T,_=tasks("../mid1/dev.txt"); B=json.load(open("run/dev_base.json")); K=[unpack(b["prog"]) for b in B.values() if b["prog"]]; r=random.Random("made"); XS=[x for X,_ in T.values() for x in X if len(x)>=2]
C={"first over 5":lambda x:x[0]>5,"first even":lambda x:x[0]%2==0,"longer than 5":lambda x:len(x)>5,"last over first":lambda x:x[-1]>x[0]}; n=0
for _ in range(20000):
    if n==36: break
    k=("I","A","C")[n%3]; a,b=r.sample(K,2); X=r.sample(XS,32); A,D=runs(a,X),runs(b,X); c=r.choice(sorted(C))
    if None in A or None in D: continue
    if k=="I": Y=[u if C[c](x) else v for x,u,v in zip(X,A,D)]; q=[C[c](x) for x in X[:16]]
    elif k=="A": Y=runs(a,D); q=[1]*8+[0]*8
    else: Y=[u+v for u,v in zip(A,D)]; q=[1]*8+[0]*8
    if None in Y or not 4<=sum(q)<=12 or any(len(y)>40 for y in Y) or len(set(Y))<12 or any(sum(y==z for y,z in zip(Y,W))>(26 if k=="I" else 12) for W in(X,A,D)): continue
    print(f"m{n:02d}{k} 32"); [print(len(x),*x,len(y),*y) for x,y in zip(X,Y)]; n+=1
