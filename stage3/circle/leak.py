"""The search must not change when the hidden program is not there at all: once with the truth worked out first, once from the bare answers in a fresh process without the world maker's machines."""
from form import *; W_,M,Z=open_world("h5"); X=questions(W_.seed); z=[z for z in Z if z["n"]==4][0]; row=[W_.ask(4,x) for x in X]; res=[]
for t in(True,False):
    B=Bench(X); B.start([vid(v) for v in row]); t and truth(B,z["flat"],M); q=[search(B,j)[0] for j in(Follow(),Short())]; res.append([[(B.path[h[2]],h[3],round(h[0],6)) for h in d["holes"]] for o in q for d in o])
print("the same search with and without the truth:",res[0]==res[1],sum(map(len,res[0])),"holes")
