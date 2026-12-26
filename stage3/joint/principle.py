"""From causes to principles. A cause explains one scene. A principle is a sentence about when things happen that needs no new numbers in a scene it has never seen, and still says more than chance there.
Sentences: the next wait is  const (this cause's usual one) | like the last | like the mean of the last few | goes with the other phase | sums of these. All are counted in bits a wait against `no law` (as likely now as ever, at this cause's own mean rate)."""
import numpy as np
WORDS=("usual","last","lately","other phase")
def waits(t,kind,S,seg=None):
    """-> for every kind: rows (log wait, log of the last like it, mean of the last five, log of the wait just before)"""
    i=np.flatnonzero(kind>=0); k=kind[i]; x=t[i]; w=np.log(np.maximum(np.diff(x),1e-3)); ok=(k[1:]==(k[:-1]+1)%S)&(np.ones(len(w),bool) if seg is None else seg[i[1:]]==seg[i[:-1]]); out=[]
    for s in range(S):
        j=[q for q in range(len(w)) if ok[q] and k[q]==s]; H=[]; R=[]
        for q in j:
            if len(H)>=5: R.append((w[q],H[-1],np.median(H[-5:]),w[q-1] if S==2 else H[-2]))
            H.append(w[q])
        out.append(np.array(R) if R else np.zeros((0,4)))
    return out
def bits_none(y,m): x=np.exp(y); return -(x/m)/np.log(2)-np.log2(m)                                 # exponential, density over seconds
def bits(y,mu,sd):  # a heavy-tailed bell over log wait, so that one odd wait does not decide
    z=(y-mu)/sd; c=np.log2(1/(sd*np.pi*np.sqrt(3)/2*1.0)) ; p=2/(np.pi*np.sqrt(3))/(1+z*z/3)**2/sd; return np.log2(.98*p+.02*.1)-y/np.log(2)
def fit(R,use):
    y=R[:,0]; X=np.c_[np.ones(len(y)),R[:,list(use)]] if len(use) else np.ones((len(y),1)); w=np.ones(len(y))
    for _ in range(15): b=np.linalg.lstsq(X*w[:,None]+0,y*w,rcond=None)[0] if len(use)==0 else np.linalg.solve((X*w[:,None]).T@X+1e-3*np.eye(X.shape[1]),(X*w[:,None]).T@y); e=y-X@b; s=max(1.48*np.median(np.abs(e)),.015); w=1/(1+(e/s)**2/3)
    return b,s
def say(R,use,b): return b[0]+(R[:,list(use)]@b[1:] if len(use) else 0)
