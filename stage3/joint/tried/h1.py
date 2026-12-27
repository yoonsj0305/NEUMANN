import sys,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from hearts import *
for r in DEV:
    x=signal(r); b=beats(r); W,cur,hist,c=explain(x,float(sys.argv[1])); s,k=score(W,cur,b); m,f=classic(x); m2,f2=classic(x,True)
    print(r,"true",len(b),"events",W.n,"| together F1",s,"causes",[(int(z['n']),round(60/np.exp(z['lm'][0])),round(float(z['ls'][0]),2)) for z in cur[1].c],hist,"cpu",round(c,1),"| classic",match(f,b),"ica",match(f2,b),"loudest",match(peaks(x)/FS,b),flush=True)
