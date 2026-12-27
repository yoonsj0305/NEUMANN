"""Afterwards, no new claim: where integ stopped, was the next hidden operation there to be found? The finished library, plus one missing hidden operation as it truly is: do the problems then need it (it is not withdrawn), and how many more are explained?"""
from main import *
import glob
for k,i,ms in PLAN:
    if i%2!=int(sys.argv[1]): continue
    r=json.load(open(f"run/{k}{i}_integ1.json")); M,cs,E=world(k,i,ms); miss=[j for j,x in enumerate(r["formed"]) if x is None]; out=[]
    for j in [None]+miss:
        L.clear_(); L.grow_(1); L.set_(3,16,0,36.); [L.add_(len(c["x"]),flat(c["x"],c["y"])) for c in cs]; [L.give_(ct.byref(Mc(h).c)) for h in r["lib"]]; n0=L.nform_()
        if j is not None: L.give_(ct.byref(M[j].c))
        dm=(ct.c_int*2)(); L.again_(1,0.,dm); kept=j is not None and any(b==M[j].b for b in [Mc(h).b for h in lib()]); c=len(done(cs))
        if j is None: base=c
        else: out.append(dict(op=j,kept=kept,more=c-base,problems=sum(j in q["need"] for q in cs)))
    print(json.dumps(dict(kind=k,world=i,formed=[x is not None for x in r["formed"]],closed=base,missing=out)),flush=True)
