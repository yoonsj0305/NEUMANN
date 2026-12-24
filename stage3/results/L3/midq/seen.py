"""Which hidden columns can be read off the shown examples alone (first 16)? python3 seen.py > seen.txt. A property of the data; nothing is searched.
map: as many outputs as inputs, so a value stands beside every element | keep: the output is a subsequence of the input, so kept/dropped stands beside every element,
exactly where only one way to embed it exists | one: a single number, the last value of some column"""
from defs import *; import collections
def ways(x,y):
    w=[1]+[0]*len(y)
    for e in x:
        for j in range(len(y),0,-1):
            if y[j-1]==e: w[j]+=w[j-1]
    return w[-1]
c=collections.Counter(); amb=[]
for i in ALL:
    E=ex(i)[:16]; m=all(len(x)==len(y) for x,y in E); W=[ways(x,y) for x,y in E]; k=all(W); o=all(len(y)==1 for x,y in E)
    f='one' if o and not k else 'keep' if k and not m else 'map' if m else 'one' if o else 'other'; c[f]+=1; u=sum(w==1 for w in W); print(i,f,'one way in',u,'of 16' if k else ''); 
    if f=='keep': amb.append(u)
print(dict(c),'| keep tasks: examples with one embedding, median',sorted(amb)[len(amb)//2],'fewest',min(amb))
