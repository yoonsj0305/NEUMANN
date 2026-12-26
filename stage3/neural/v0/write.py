"""The net writes structures: beam decoding of parts (or whole terms) in the engine's language, and code lengths of given structures."""
from net import *
import functools
OPN=['inc','dec','dbl','half','sq','add','sub','mul','div','mod','max','min']; LV=['x','r1','r2','r3']; HL=['#0','#1']
def ar(t,lib): return (1 if t<5 else 2) if t<12 else 0 if t<18 else lib[t-18]['arity']
def totoks(term,names):
    """prefix tokens of a term; names: concept name -> index"""
    if isinstance(term,str): return [12+LV.index(term)] if term in LV else [16+HL.index(term)] if term in HL else [18+names[term]]
    return [OPN.index(term[0]) if term[0] in OPN else 18+names[term[0]]]+[x for c in term[1:] for x in totoks(c,names)]
def toterm(tk,lib):
    it=iter(tk)
    def rd():
        t=next(it)
        if t>=12 and t<16: return LV[t-12]
        if t in(16,17): return HL[t-16]
        nm=OPN[t] if t<12 else f'c{t-18}'; n=ar(t,lib); return nm if n==0 else (nm,)+tuple(rd() for _ in range(n))
    return rd()
@functools.lru_cache(None)
def _fn(M):
    return jax.jit(enc),jax.jit(lambda p,h,prev,pos:jax.nn.log_softmax(dec(p,h,prev,pos,M)))
def beam(p,rows,M,W,lib,whole=False,extra=0.0):
    """rows: B x 13 x 5 -> for each problem [(log probability, tokens)], best first. The grammar is enforced; hole 1 needs hole 0 before it; no holes in whole terms."""
    E_,D_=_fn(M); B=len(rows); h=np.asarray(E_(p,feats(rows))); nt=18+len(lib); A=np.array([ar(t,lib) for t in range(nt)])
    pre=np.full((B,1,M),V,np.int32); sc=np.zeros((B,1)); need=np.ones((B,1),int); hol=np.zeros((B,1),int); done=[[] for _ in range(B)]
    for pos in range(M):
        w=sc.shape[1]; pad=W-w; P=np.concatenate([pre,np.full((B,pad,M),V,np.int32)],1) if pad else pre
        lg=np.asarray(D_(p,jnp.repeat(h[:,None],W,1),P,jnp.full((B,W),pos)))[:,:w,:nt].astype(np.float64); s=sc[...,None]+lg; nd=need[...,None]-1+A
        s=np.where(nd>M-pos-1,-np.inf,s)
        if whole: s[:,:,16:18]=-np.inf
        else: s[:,:,17]=np.where(hol>=1,s[:,:,17],-np.inf)
        f=s.reshape(B,-1); k=min(W,f.shape[1]); ix=np.argpartition(-f,k-1,1)[:,:k]; ix=np.take_along_axis(ix,np.argsort(-np.take_along_axis(f,ix,1),1),1); v=np.take_along_axis(f,ix,1); pa,tk=ix//nt,ix%nt; b=np.arange(B)[:,None]
        pre=pre[b,pa].copy(); pre[:,:,pos]=tk; need=need[b,pa]-1+A[tk]; hol=np.maximum(hol[b,pa],(tk==16)*1+(tk==17)*2); sc=v.copy()
        for i in range(B):
            for j in np.nonzero((need[i]==0)&np.isfinite(sc[i]))[0]: done[i].append((sc[i,j],tuple(int(x) for x in pre[i,j,:pos+1])))
        sc[need==0]=-np.inf
        if not np.isfinite(sc).any(): break
    return [sorted(d,key=lambda x:-x[0]) for d in done]
def codelen(p,rows,seqs,M):
    """log probability of each token sequence given each problem: B x len(seqs)"""
    E_,D_=_fn(M); h=np.asarray(E_(p,feats(rows))); out=np.zeros((len(rows),len(seqs))); n=max(len(s) for s in seqs)
    for i0 in range(0,len(seqs),256):
        Q=seqs[i0:i0+256]; pre=np.full((len(rows),256,M),V,np.int32)
        for pos in range(n):
            lg=np.asarray(D_(p,jnp.repeat(h[:,None],256,1),pre,jnp.full((len(rows),256),pos)))
            for j,s in enumerate(Q):
                if pos<len(s): out[:,i0+j]+=lg[:,j,s[pos]]; pre[:,j,pos]=s[pos]
    return out
def rows_of(o):
    """the shown terms as rows, directly and (if non-negative) as first differences, the two readings the engine uses"""
    f=o['fit']; R=[[(o['offset']+m,f[m-1],f[m-2],f[m-3],f[m]) for m in range(3,16)]]; d=[b-a for a,b in zip(f,f[1:])]
    if min(d)>=0: q=[(o['offset']+1+m,d[m-1],d[m-2],d[m-3],d[m]) for m in range(3,15)]; R.append(q+q[-1:])
    return R
