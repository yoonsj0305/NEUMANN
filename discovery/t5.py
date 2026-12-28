from library import *
u=np.linspace(-1.5,2,600)
for nm,f,df in(("exp",lambda u:2-1.5*np.exp(-1.2*u),lambda u:1.8*np.exp(-1.2*u)),("sin",lambda u:np.sin(2*u)+1,lambda u:2*np.cos(2*u)),("tanh",lambda u:np.tanh(u),lambda u:1-np.tanh(u)**2)):
    t=(-1.5,u[1]-u[0],f(u),df(u)); a=time.process_time(); r=sorted(exacts(t),key=lambda c:c[0]); print(nm,[(z[1],"%.1e"%z[0],np.round(z[2][:z[5]],3).tolist()) for z in r[:4]],"%.0f s"%(time.process_time()-a)); T=exact_table(r[0],t); print("   far:",T[0],T[0]+T[1]*(len(T[2])-1))
