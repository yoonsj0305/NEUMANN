import sys, json, time, random
sys.path.insert(0,'.')
from ext1 import *
import tasks as T
voc=setup()
lib=load_modules(voc,["mul1"])
mod=json.loads((OUT/"checks"/"add2_module.json").read_text())
lib["binary_addition"]=Module(mod,voc); LIB_CTX["binary_addition"]=lib["binary_addition"]
td=TaskData("binary_multiplication",voc)
G=("fold",("call","binary_addition",("acc",),("call","binary_addition",("acc",),("call","mul1",("X",1),("e",)))),("const","0"),("rev",("tokens",("X",0))))
out={}
for lo,hi,n in [(11,20,500),(21,30,500),(31,40,500),(41,100,200),(101,500,int(sys.argv[1]))]:
    r=random.Random("proto:%d-%d"%(lo,hi)); t=time.process_time()
    ex=[T.draw("binary_multiplication",r,lo,hi) for _ in range(n)]
    envs=[env_of_prompt(p,td.kind,td.k) for p,_,_ in ex]
    for m in lib.values(): m.memo.clear()
    o=eval_expr(G,envs,lib)
    ok=sum(v is not None and list(v)==[a for a in y if a!="<eos>"] for v,(p,y,_) in zip(o,ex))
    none=sum(v is None for v in o)
    out["%d-%d"%(lo,hi)]=(ok/n, n, none, round(time.process_time()-t,1))
    print(lo,hi,out["%d-%d"%(lo,hi)],flush=True)
# independent check with python integers on fresh long examples
r=random.Random("proto:intcheck"); bad=0; N=100
ex=[T.draw("binary_multiplication",r,101,500) for _ in range(N)]
envs=[env_of_prompt(p,td.kind,td.k) for p,_,_ in ex]
o=eval_expr(G,envs,lib)
for v,(p,y,n) in zip(o,ex):
    s="".join(p[1:-1]); a,b=s.split("*")
    A=int(a[::-1],2); B=int(b[::-1],2); prod=A*B
    want=bin(prod)[2:][::-1] if prod else "0"
    got="".join(v) if v is not None else None
    bad += got!=want
print("intcheck 101-500: wrong", bad, "of", N, "| example lens", len(a), len(b), "product bits", len(want))
