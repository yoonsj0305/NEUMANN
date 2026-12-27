from go import *
pool=machines("h"); random.Random("dev").shuffle(pool); w=pool[0:4]; M=[m for _,m in w]; cs=strict(M,"dev "+w[0][0],n=48)
L.clear_(); [L.add_(3,flat(c["x"],c["y"])) for c in cs]; L.set_(3,16,0,12.); print(L.express_()); L.flat_(); print("believe, sec per problem (flat)",L.test_(1)); 
for s in(3.,): print(L.joint_(0,s,1,0,0.,1.),L.rounds__(),"net",L.test_(1))
