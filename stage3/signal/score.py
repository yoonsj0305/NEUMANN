"""The judge: the only program that opens the circuits. Machines are run on the unseen part from the total signal alone; a machine is real if one circuit is on when it says so, and clearly more so (by .2) than on the same hours of other days."""
from core import *
def real(h,ev,t0,X,M,a,b):
    """best agreement of every machine with one circuit on samples a..b -> F1, circuit, precision, recall"""
    nm,T=truth(h,ev.dt,t0,ev.Y.shape[1]); g=np.isfinite(ev.Y).all(0)[a:b]; out=[]
    for m,(_,x) in zip(M,X):
        best=(0.,"",0.,0.)
        for q,c in zip(nm,T):
            k=g&np.isfinite(c[a:b]); u=c[a:b][k]>max(15,.4*float(m.da.max())); f1=lambda w:2*float((u&w).sum())/max(u.sum()+w.sum(),1); w=x[a:b][k]; f=f1(w); hit=float((u&w).sum())
            if f>best[0] or not best[1]:
                luck=max(f1(np.roll(x[a:b],d*int(86400/ev.dt))[k]) for d in(1,2,3))                  # the same machine at the same hours of other days
                if f-luck>=.2 or f<.5: best=(round(f,3),q,round(hit/max(w.sum(),1),2),round(hit/max(u.sum(),1),2))
        out.append(best)
    return out
def total(res,least=.5):
    """different real causes found, the sum of their agreement, and machines that agree with nothing"""
    b={}
    for f,q,_,_ in res:
        if f>=least: b[q]=max(b.get(q,0),f)
    return len(b),round(sum(b.values()),2),sum(f<least for f,_,_,_ in res)
