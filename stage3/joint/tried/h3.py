import sys,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from beats import *
for r in DEV:
    x=signal(r); b=beats(r); Sc=Beats(x); cur,info=explain(Sc,from_rest,float(sys.argv[1]),most=6); ts=[Sc.t[c.kind>=0] for c in cur.C]; m,f=classic(x); m2,f2=classic(x,True); f1=[max((match(t+o,b),o) for o in(-.08,-.04,0,.04,.08)) for t in ts]
    print(r,"rho",round(Sc.rho,1),"bits",info["bits"],info["stat"],"cpu",info["cpu"],"| causes (events, a minute, spread, F1 with the hidden heart, F1 with the mother by ica)",[(c.n,round(60/np.exp(c.lm[0])),round(float(c.ls[0]),3),q,match(t,m2)) for c,q,t in zip(cur.C,f1,ts)],"| classic",match(f,b),"ica",match(f2,b),flush=True)
