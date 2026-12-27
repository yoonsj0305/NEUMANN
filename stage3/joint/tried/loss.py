"""Where does what the network knows get lost when it is turned into structure? One thing is changed at a time: how many rules, how many questions the teacher is asked, which words, what stands at the end of a rule (a number or a formula), one tree or a sum of small ones. Open homes only. Loss: pinball at 10/50/90%, four horizons."""
import sys; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); import os; os.environ["OUT"]="/home/claude/neumann/stage3/signal/out"; from exam import *; from sklearn.tree import DecisionTreeRegressor as DT; from sklearn.ensemble import HistGradientBoostingRegressor as GB
import jax,jax.numpy as jnp
Q3=np.array([.1,.5,.9]); SC=np.array([30.,60.,100.,120.]); sq=lambda y:np.arcsinh(y/SC[None,:,None]); un=lambda z:np.sinh(z)*SC[None,:,None]
def loss(q,y): d=y[...,None]-q; return float(np.maximum(Q3*d,(Q3-1)*d).mean())
def tree(X,T,Xt,leaves,least=40): m=DT(max_leaf_nodes=leaves,min_samples_leaf=least,random_state=0).fit(X,T); return m,m.predict(Xt)
def formulas(X,T,Xt,leaves,least=400,lam=30.):
    m=DT(max_leaf_nodes=leaves,min_samples_leaf=least,random_state=0).fit(X,T); a,b=m.apply(X),m.apply(Xt); mu,sd=X.mean(0),X.std(0)+1e-3; f=lambda x:np.c_[np.clip((x-mu)/sd,-4,4),np.ones(len(x))]; P_=np.zeros((len(Xt),T.shape[1])); FX,FT=f(X),f(Xt)
    for l in np.unique(a): i=a==l; A=FX[i]; w=np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@T[i]); P_[b==l]=FT[b==l]@w
    return P_
def boost(X,T,Xt,it=60,cap=15000,seed=0):
    i=np.random.default_rng(seed).permutation(len(X))[:cap]; return np.stack([GB(max_iter=it,learning_rate=.15,max_leaf_nodes=16,early_stopping=False).fit(X[i],T[i,k]).predict(Xt) for k in range(T.shape[1])],1)
def forward(net,X):
    p,mu,sd,sc=net; x=np.clip((X-mu)/sd,-5,5); h1=np.tanh(x@p["a"]+p["b"]); h2=np.tanh(h1@p["d"]+p["e"]); return h2,np.sort((h2@p["f"]+p["c"]).reshape(-1,4,9),2)*sc[None,:,None]
REDD=["r1","r3","r2","r4","r5","r6"]; ALL=REDD+["u1","u2","u5"]; tot={}
for h in sys.argv[1:]:
    one=h[0]!="r"; ev,t0,end,s0=home(h); b=times(ev,s0,ev.Y.shape[1],every(ev)*3); yb=change(ev,b); Pb=past(ev,b); a=times(ev,0,s0,every(ev)); ya=change(ev,a); Pa=past(ev,a); x,wo,y=pool([z for z in(ALL if one else REDD) if z!=h],one); r=np.random.default_rng(0); j=r.permutation(len(x))[:60000]
    M=discover(ev,end=end)[0]
    for m in M: m.end=s0
    X=run(ev,np.zeros((ev.n,1),np.float32),M); Wa,nm=words(ev,M,X,a); Wb,_=words(ev,M,X,b)
    net=learner(x,y,Pb[:2],"N",steps=4500,give=True)[1]; net=learner(Pa,ya,Pb[:2],"N",start=net,rate=1e-3,give=True)[1]; pick=[0,4,8]; Ha,Na=forward(net,Pa); Hb,Nb=forward(net,Pb); Hx,Nx=forward(net,x[j]); T=lambda q:sq(q[:,:,pick]).reshape(len(q),-1); back=lambda z:np.sort(un(z.reshape(-1,4,3)),2)
    res={}; res["N"]=loss(Nb[:,:,pick],yb); YY=np.r_[y[j],ya]; RB=Rules(np.r_[wo[j],words(ev,[],[],a)[0]],squash(YY),YY,least=100); RB.keep=min(RB.keep,30); res["R from data"]=loss(RB(words(ev,[],[],b)[0])[:,:,pick],yb)
    res["40 rules, own moments, machine words"]=loss(back(tree(Wa,T(Na),Wb,40)[1]),yb); res["400 rules"]=loss(back(tree(Wa,T(Na),Wb,400,10)[1]),yb); res["network's own inputs, 40"]=loss(back(tree(Pa,T(Na),Pb,40)[1]),yb); res["network's own inputs, 400"]=loss(back(tree(Pa,T(Na),Pb,400,10)[1]),yb)
    XX=np.r_[Pa,x[j]]; TT=np.r_[T(Na),T(Nx)]; res["many more questions, own inputs, 400"]=loss(back(tree(XX,TT,Pb,400,20)[1]),yb); res["many more questions, own inputs, 4000"]=loss(back(tree(XX,TT,Pb,4000,8)[1]),yb)
    res["12 rules with formulas, machine words"]=loss(back(formulas(Wa,T(Na),Wb,12)),yb); res["12 rules with formulas, own inputs, more questions"]=loss(back(formulas(XX,TT,Pb,12)),yb); res["40 rules in the network's inner words"]=loss(back(tree(np.r_[Ha,Hx],TT,Hb,40)[1]),yb)
    c=time.process_time(); res["sum of small trees, taught, own inputs"]=loss(back(boost(XX,TT,Pb)),yb); res["sum of small trees, machine words"]=loss(back(boost(Wa,T(Na),Wb)),yb)
    i=r.permutation(len(XX))[:15000]; YA=np.r_[ya,y[j]]; q=np.stack([np.stack([GB(loss="quantile",quantile=t,max_iter=60,learning_rate=.15,max_leaf_nodes=16,early_stopping=False).fit(XX[i],np.arcsinh(YA[i,k]/SC[k])).predict(Pb) for t in Q3],1) for k in range(4)],1); res["sum of small trees straight from data"]=loss(np.sort(un(q),2),yb); c=time.process_time()-c
    for k in(4,8,16): S_=Ha-Ha.mean(0); u,s,v=np.linalg.svd(np.r_[S_,Hx-Ha.mean(0)][::5],full_matrices=False); p,_,_,sc=net; hh=(Hb-Ha.mean(0))@v[:k].T@v[:k]+Ha.mean(0); res[f"network squeezed to {k} inner numbers"]=loss((np.sort((hh@p['f']+p['c']).reshape(-1,4,9),2)*sc[None,:,None])[:,:,pick],yb)
    print(h,{k:round(v,1) for k,v in res.items()},"trees cpu",round(c,1),flush=True)
    for k,v in res.items(): tot.setdefault(k,[]).append((v/res["N"],(res["R from data"]-v)))
R_=np.array([v[1] for v in tot["N"]])
for k,v in tot.items(): print(f"{k:55} loss against N {np.exp(np.mean(np.log([z[0] for z in v]))):.4f}   kept of the advantage {sum(z[1] for z in v)/R_.sum():.2f}")
