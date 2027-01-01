import sys,os,json,shutil; H="/tmp/lab/w10/F/code"; sys.path[:0]=[H,H+"/test"]
import warnings; warnings.filterwarnings("ignore"); import multiprocessing as mp,others; from generations import meet; from neumann import Neumann; from sayings import heard
D=json.load(open("/tmp/lab/w10/F/r/generations.json")); P={p["id"]:p for p in others.load("life")}; h="/tmp/lab/w10/F/Gc"; shutil.rmtree(h,ignore_errors=True); os.makedirs(h); n=Neumann(h); n.save()
for i,gain,ok,whole,e in D[0]["new"]:
    L=[None]*P[i]["d"]
    for j,x in zip(gain,e): L[j]=x
    heard(n.store,L,i)
print(n.sleep(learn=True,retry=False)[0]); n.save()
g=[x[0] for x in D[2]["new"]]+[x[0] for x in D[1]["new"]]; g=list(dict.fromkeys(g))
with mp.get_context("fork").Pool(2) as q: R=q.map(meet,[(h,P[i],.01) for i in g],chunksize=1)
json.dump(R,open("/tmp/lab/w10/F/r/generations_control.json","w")); R={r["id"]:r for r in R}; N={r["id"]:r for r in json.load(open("/tmp/lab/w10/F/r/life_none.json"))["R"]}
for k,C,nm in((1,N,"empty head, again"),(2,R,"first generation's knowledge, again"),(1,R,"first generation's knowledge, again")):
    a=b=c=d=0
    for i,gain,ok,whole,e in D[k]["new"]:
        for j,o in zip(gain,ok): a+=1; b+=o; kn=(C[i].get("known") or [False]*9)[j]; c+=kn; d+=kn and o
    print("generation",k+1,"laws",a,"right",b,"| of them also known with",nm,c,"right",d)
