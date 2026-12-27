"""After the main test (see the end of CONTRACT.md): the same arms without the early stop. python3 after.py <lane> <of>"""
from main import *; ct.c_double.in_dll(L,"WHOLE").value=1e9; lane,of=int(sys.argv[1]),int(sys.argv[2]); O={}
for w,(nm,m) in enumerate(pick):
    if w%of!=lane: continue
    E=exam(m,nm); O[nm]={}
    for n,a,s in((64,"few",25.),(32,"few",25.),(64,"win",25.),(32,"win",25.),(64,"few",100.)): O[nm][f"{a} {n} {s:.0f}"]=one_run(nm,m,(n,3,0,True),a,s,1,E,None); json.dump(O,open(f"run/after{lane}.json","w"))
