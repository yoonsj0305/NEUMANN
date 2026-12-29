"""Sparing its own work: a part is a whole of parts in a row (their stretches add up), so a row between two places where something branches is one part, and what hangs at the end of a branch carries just what is asked beyond it.
The whole is folded to the places where something is really decided, solved there, and unfolded again. Nothing is lost."""
import numpy as np
from whole import *
def fold(w):
    J=w.J; on=np.isfinite(w.r); held=w.fix.ravel(); load=w.load[:,:,0].copy(); L=len(load); P={}; at=[set() for _ in range(J)]; zero=np.zeros(L); gone=[]; ends=[]
    for e in np.flatnonzero(on):
        a,b=int(w.a[e]),int(w.b[e]); P[int(e)]=[a,b,[(int(e),1)],[zero],zero]; at[a].add(int(e)); at[b].add(int(e))
    def turn(k): # a row is counted from its first joint; what is asked inside it is put on its last
        a,b,m,O,Q=P[k]; load[:,b]-=Q; load[:,a]+=Q; P[k]=[b,a,[(e,-s) for e,s in m[::-1]],[Q-o for o in O[::-1]],Q]
    todo=[j for j in range(J) if not held[j]]; new=w.E
    while todo:
        j=todo.pop(); ks=list(at[j])
        if held[j] or not ks or len(ks)>2: continue
        if len(ks)==1:
            k=ks[0]
            if P[k][1]!=j: turn(k)
            o=P[k][0]; F=load[:,j].copy(); ends.append((P.pop(k),F)); at[o].discard(k); at[j].clear(); load[:,o]+=F; near=[o]
        else:
            k1,k2=ks
            if P[k1][1]!=j: turn(k1)
            if P[k2][0]!=j: turn(k2)
            x,_,m1,O1,Q1=P[k1]; _,y,m2,O2,Q2=P[k2]
            if x==y or k1==k2: continue
            q=load[:,j].copy(); P[new]=[x,y,m1+m2,O1+[q+o for o in O2],q+Q2]; load[:,y]+=q; del P[k1],P[k2]; at[x].discard(k1); at[y].discard(k2); at[x].add(new); at[y].add(new); at[j].clear(); new+=1; near=[x,y]
        load[:,j]=0; todo+=[z for z in near if not held[z] and len(at[z])<=2]
    rows=list(P.values()); left=sorted({z for a,b,*_ in rows for z in(a,b)}|set(np.flatnonzero(held).tolist())); ix={j:i for i,j in enumerate(left)}
    def law(rows):
        E=np.array([e for r in rows for e,_ in r[2]],int); S=np.array([s for r in rows for _,s in r[2]],float); O=np.array([o for r in rows for o in r[3]]).T.reshape(L,-1); st=np.r_[0,np.cumsum([len(r[2]) for r in rows])[:-1]].astype(int); of=np.repeat(np.arange(len(rows)),[len(r[2]) for r in rows]); return E,S,O,st,of
    E,S,O,st,of=law(rows)
    def table(F,_=None): c,dc=w.curve(S*(F[:,of]-O),E); return np.add.reduceat(S*(w.r[E]*c-w.lift[E]),st,1),np.add.reduceat(w.r[E]*dc,st,1)
    v=w.val.reshape(-1,J); f=Whole([ix[r[0]] for r in rows],[ix[r[1]] for r in rows],np.ones(len(rows)),load[:,left],{(ix[j],0):0. for j in np.flatnonzero(held)},curve=Curve(table=table)); f.hold(v[:,left]); f.soil=w.soil
    def unfold(T):
        u=np.zeros((L,J)); u[:,left]=T.u; fl=np.zeros((L,w.E))
        def walk(row,F):
            a,b,m,Os,Q=row; e=np.array([q for q,_ in m]); s=np.array([q for _,q in m],float); f_=s*(F[:,None]-np.array(Os).T.reshape(L,-1)); c,_=w.curve(f_,e); d=np.cumsum(s*(w.r[e]*c-w.lift[e]),1); fl[:,e]=f_; nx=np.where(s>0,w.b[e],w.a[e]); u[:,nx]=u[:,[a]]-d
        for r,F in zip(rows,T.f.T): walk(r,F)
        for r,F in ends[::-1]: walk(r,F)
        return u,fl
    return f,unfold
