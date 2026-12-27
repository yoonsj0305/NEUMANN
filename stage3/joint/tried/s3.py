import sys,warnings,pickle; warnings.filterwarnings("ignore"); sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from eye import *
class Blank:
    def __call__(s,x,i): h=look(x,i)[:,:-1]; h=h-h.mean(1,keepdims=True); return h/np.sqrt((h*h).sum(1,keepdims=True)+1e-6)
CUT=40*FS; same=lambda Sc,a,b: match(Sc.t[a.kind>=0],Sc.t[b.kind>=0])
def study(rec,propose,limit,starts=3,cut=CUT,whole=True):
    x=signal(rec); raw=x; x=together(x,cut) if whole else x; b=beats(rec); A,B=Beats(x[:,:cut]),Beats(x[:,cut:]); T=time.process_time(); best,S=stories(A,propose,limit,starts,same,most=6); D,rest=says(B,best.C,go_on=True); t0=cut/FS; m,_=classic(raw); m2,_=classic(raw,True); out=[]
    for k,c in enumerate(D):
        t=B.t[c.kind>=0]+t0; f=full(B,c)+t0; z=lambda u,v:float(match(u,v[v>=t0])); w=worth(B,D,rest,k)
        out.append(dict(n=int(best.C[k].n),per=round(60/float(np.exp(c.lm[0]))),spread=round(float(c.tight[0]),3),slow=c.slow,parts=len(c.parts)+1,support=best.C[k].support,unseen=round(w),child=z(t,b),child_full=z(f,b),mother=max(z(f,m),z(f,m2))))
    return dict(rec=rec,bits=[s[1]["bits"] for s in S],causes=out,cpu=round(time.process_time()-T,1),classic=float(match(classic(raw)[1][classic(raw)[1]>=t0],b[b>=t0])),ica=float(match(classic(raw,True)[1][classic(raw,True)[1]>=t0],b[b>=t0]))),(A,B,best,S,D)
def show(r): print(r["rec"],"bits",r["bits"],"cpu",r["cpu"],"| classic",r["classic"],"ica",r["ica"]); [print("     ",c) for c in r["causes"]]; sys.stdout.flush()
if __name__=="__main__":
    for rec in sys.argv[2:]: show(study(rec,by_eye(Blank()),float(sys.argv[1]))[0])
