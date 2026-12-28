from library import *
P=norm(measured()); lo,hi=-2.,2.; h=curve0(jax.random.PRNGKey(0),()); t=table(h,lo,hi); install(0,t); print("table",np.isfinite(t[2]).all(),np.isfinite(t[3]).all())
for q in P: print(q["name"],q["Z"].shape,write(q,["sq","inv","F0"],1.)[:2],flush=True)
