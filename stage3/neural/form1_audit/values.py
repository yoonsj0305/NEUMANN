"""A2: do the learning runs fix the NUMBER each hidden state carries? The true state sequence is given; for every state, which numbers 0..7 would have produced everything seen in it.
Later readings compute with that number, so a representation right in every transition can still carry the wrong numbers."""
import json,lzma,itertools
from audit_ev import ev
for p in json.load(lzma.open('../form1/dev/dev_v2.json.xz')):
    if not p['later']: continue
    L=p['law']
    if p['kind']=='J':
        n=0; tot=0
        for v in itertools.product(range(8),repeat=len(L['live'])):
            m=dict(zip(L['live'],v))
            if all(ev(p['g'],dict(x=i,r1=y[i-1],r2=y[i-2],s=m[S[i]],p=m[S[i-1]]))==y[i] for y,S in zip(p['traj'][:64],p['states']) for i in range(3,16)): n+=1
        print(p['id'],'assignments of numbers to the states that explain everything:',n); continue
    a={}; n=1
    for s in L['live']:
        a[s]=[v for v in range(8) if all(ev(p['g'],dict(x=i,r1=y[i-1],r2=y[i-2],s=v,p=0))==y[i] for y,S in zip(p['traj'][:64],p['states']) for i in range(3,16) if S[i]==s)]; n*=len(a[s])
    print(p['id'],p['g'],'numbers possible for each state',a,'assignments',n)
