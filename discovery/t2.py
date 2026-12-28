from core import *; from concept import *
d=sys.argv[1]; o,N,y=official(d); X,Y=o["train"]; r=np.random.default_rng(0); q=r.permutation(len(Y)); tr,va=q[:-500],q[-500:]; sy=Y.std()
for K,out in((1,False),(2,False),(1,True),(3,False)):
    t=time.process_time(); m=CNet(X[tr],Y[tr]/sy,X[va],Y[va]/sy,K=K,out=out,starts=1,steps=6000); g,sp=m.curves(X[va]); print(d,"K",K,"out",out,"unseen %.2e"%m.v,"fit %.2e"%m.f,"ID %.2e OOD %.2e"%tuple(nmse(m(o[a][0])*sy,o[a][1]) for a in("test_id","test_ood")),"spread",np.round(sp,3).tolist(),"cpu %.0f"%(time.process_time()-t),flush=True)
