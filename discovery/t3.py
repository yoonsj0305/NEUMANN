from read import *; from concept import *
d=sys.argv[1]; K=int(sys.argv[2]); S=float(sys.argv[3]); o,N,y=official(d); X,Y=o["train"]; r=np.random.default_rng(0); q=r.permutation(len(Y)); tr,va=q[:-500],q[-500:]; sy=Y.std(); sx=np.sqrt(np.mean(X**2,0)); say_=lambda e:say(e,[f"{a}/{s:.3g}" for a,s in zip(N,sx)])
m=CNet(X[tr],Y[tr]/sy,X[va],Y[va]/sy,K=K,starts=1,steps=6000); print("net unseen %.2e"%m.v,flush=True); u=tr[:1500]
R=Reading(X[u]/sx,Y[u]/sy,X[va]/sx,Y[va]/sy,m.curves(X[u])[0],m.curves(X[va])[0],np.asarray(m.P["w"]),m.P["b"],sec=S,log=lambda t:print(t,flush=True)); v,f,e=R.run()
print("law ID %.2e OOD %.2e"%tuple(nmse(value(o[a][0]/sx,e)*sy,o[a][1]) for a in("test_id","test_ood")),"\n",say_(e))
