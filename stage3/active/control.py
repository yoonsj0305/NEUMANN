"""Things with no small inside: does the table claim to hold them? answers drawn by a hash of the question; and answers of an unsolved problem with one in twenty spoiled"""
from table import *; import hashlib
def h(x,k): return hashlib.sha256(repr((k,x)).encode()).digest()
c=0
for k in range(20): t=Table(lambda X:[tuple(b%4 for b in h(x,k)[:len(x)]) for x in X]); c+=t.learn()
e=0
for k in range(20): t=Table(lambda X:[tuple(x[1:]+x[:1]) if h(x,k)[0]>=13 else tuple(x) for x in X]); e+=t.learn()
print("random answers: closed",c,"of 20 | rotl with one answer in twenty wrong: closed",e,"of 20")
