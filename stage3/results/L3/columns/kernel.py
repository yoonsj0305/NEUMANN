"""Readings and what they separate. Any term over readings Q gives equal values where all readings are equal, whatever its operations and size. So two places with equal readings and different
values prove, without search, that Q cannot express the table. Here Q = the last w values, without x (window 5 covers everything the engine can build from three lags and two differences without x or knowledge)."""
import sys,json,gzip,collections
sys.path.insert(0,'../extfail')
from solved import *
from paths import *
f=json.load(gzip.open(B+'fit.json.gz')); O={o['id']:(g,o) for g in f if g[0]=='E' for o in f[g]['eval']}
def clash(v,w):
    s={}
    for n in range(w,len(v)):
        k=tuple(v[n-w:n])
        if s.setdefault(k,v[n])!=v[n]: return True
    return False
c=collections.Counter()
for a,(g,o) in O.items():
    v=o['fit']+tr[g]['problems'][a]['judged']; k='solved' if a in RES else 'failed'; c[k]+=1
    for w in (3,5): c[k,w]+=clash(v,w)
print('proved on 30 terms that the last w values alone (no x, no other column) do not determine the next:',dict((str(k),v) for k,v in c.items()))
