"""The cause found on small wholes, tried on a real one: if spare parts vanish because a part's price grows more slowly than what it can carry, then Hanoi must keep all its loops as soon as the price grows faster (capacity grows as diameter^2.63)"""
import json; from invent import *; T=[Taste.load(f"{H}/run/taste_{k}_1.npz") for k in("frame","net")]; O={}
for x in(1.,1.5,2.,2.63,3.2,4.):
    W=hanoi(); L=W.w.length; W.price=(lambda x:lambda z,e:1.1*L[e]*z**x/40**(x-1.5)/1e6)(x); W.sizes=[8.]+W.sizes; b=rebuild(begin(W),T,np.random.default_rng(1),25.,shake=60); b=steep(b,np.random.default_rng(1),15.); O[x]=[int((b.z>0).sum()),b.price]; print(f"price ~ diameter^{x} (against capacity: power {x/2.63:.2f}): {int((b.z>0).sum())} of 34 parts kept, {int((b.z>0).sum())-31} of 3 loops; smallest pipes {int((b.z==1).sum())}",flush=True)
json.dump(O,open(f"{H}/run/why_big.json","w"))
