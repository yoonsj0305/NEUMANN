"""Lessons for the steps, made by the system for itself: write a program, show part of its table, and name every step that truly comes off next. After a step the exact part peels the table, so later lessons look like what the loop meets."""
from space import *; import random
def leaves(p,o):
    """true if every input of p sits directly under the unary operation o"""
    if p=="x": return False
    if p==(o,"x"): return True
    return all(leaves(c,o) for c in p[1:])
def strip(p,o): return "x" if p==(o,"x") else p if p=="x" else (p[0],)+tuple(strip(c,o) for c in p[1:])
def nexts(p):
    """[(step, remainder)] for a program in base operations"""
    out=[]
    if p=="x": return out
    if len(p)==2: out.append((UN.index(p[0]),p[1]))
    else:
        o=BI.index(p[0])
        if p[2] in SIMPLE and p[1]!="x": out.append((13+(o*2+0)*14+SIMPLE.index(p[2]),p[1]))
        if p[1] in SIMPLE and p[2]!="x": out.append((13+(o*2+1)*14+SIMPLE.index(p[1]),p[2]))
    for k,o in enumerate(UN):
        if leaves(p,o): out.append((69+k,strip(p,o)))
    return out
def write(r,n):
    if n==0: return "x"
    if r.random()<.2:
        k=r.randint(0,n-1); return (r.choice(BI),write(r,k),write(r,n-1-k))
    return (r.choice(UN),write(r,n-1))
def expand(p,inv): return p if p=="x" else sub(expand(inv[p[1]],inv),expand(p[2],inv)) if p[0]=="I" else (p[0],)+tuple(expand(c,inv) for c in p[1:])
def walk(r,p,stop=4,most=4):
    """[(entries of a state, set of true steps)]"""
    row=run_ids(p,range(W))
    if (row>=0).sum()<60 or len(set(row.tolist()))<6: return []
    k=r.uniform(.4,1.); row[[u for u in range(W) if r.random()>k]]=-1
    if (row>=0).sum()<12: return []
    s=L.root(P(I32(wide(row))),0); out=[]
    while G.size(p)>stop and len(out)<most:
        t=nexts(p); ch=[(a,q,L.peel(s,a,MIN)) for a,q in t]; ch=[c for c in ch if c[2]>=0]
        if not ch: break
        out.append((s,[a for a,_,_ in ch])); _,p,s=r.choice(ch)
    return out
def lesson(r,n,make=None):
    """facts, weights, state index, exact counts, true steps for about n states"""
    L.reset(); S=[];Y=[]
    while len(S)<n:
        p=make(r) if make else write(r,r.randint(5,12))
        for s,y in walk(r,p): S.append(s); Y.append(y)
    S,Y=S[:n],Y[:n]; F,Q,R,g=look(S); T=np.zeros((n,NS),np.float32)
    for i,y in enumerate(Y): T[i,y]=1
    return F,Q,R,g,T
def look(S):
    F,Q,R=seen(S); n=len(S); k=np.bincount(R,Q,n); g=np.stack([k/85,np.bincount(R,Q>.999,n)/85,np.bincount(R,minlength=n)/340,np.ones(n)],1).astype(np.float32); return F,Q,R,g
