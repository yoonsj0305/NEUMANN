from structure import *; from laws import LAWS,draw
OPS_="sq cube sqrt exp log sin cos tanh abs inv".split()
for i in map(int,sys.argv[1].split(",")):
    X,Y=draw(i,3,2000); nm=LAWS[i][1].split(); sx=np.sqrt(np.mean(X**2,0)); sy=Y.std(); Z,T=X/sx,Y/sy; t=time.process_time(); print(LAWS[i][0],flush=True); S=reduce(Z[:1700],T[:1700],Z[1700:],T[1700:],nm); t1=time.process_time()-t; s=S[-1]
    U,Y1,q=s.table(Z[:400],T[:400]); Uv,Yv,qv=s.table(Z[1700:],T[1700:]); F,k=search(U,Y1,Uv,Yv,OPS_,10.,w=q,wv=qv,seed=1); b=bits(F,400); e=s.law(b["e"]); print("   => %.0f s to find the variables, then search over %d: %.1e  law hidden %.1e  %s"%(t1,len(s.V),b["v"],np.mean((value(Z[1700:],e)-T[1700:])**2),say(b["e"],[f"u{j}" for j in range(len(s.V))])[:120]),flush=True)
