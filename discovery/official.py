"""python3 official.py <problem> <seconds> <seed> <net 0|1>      the four problems of the LLM-SR authors, judged on their own test tables"""
from neumann import *
d,sec,seed,un=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); o,N,y=official(d); l=solve(*o["train"],N,sec=sec,seed=seed,use_net=bool(un),log=lambda t:print(t,flush=True)); a,b=[nmse(l["predict"](o[t][0]),o[t][1]) for t in("test_id","test_ood")]
r=dict(problem=d,sec=sec,seed=seed,net=un,id=a,ood=b,hidden=l["hidden"],by=l["by"],cpu=l["cpu"],text=l["text"],e=l["e"]); json.dump(r,open(f"run/off_{d}_{int(sec)}_{seed}_{un}.json","w")); print(f"{d} net {un} seed {seed}: ID {a:.2e} OOD {b:.2e} cpu {l['cpu']:.0f} by {l['by']}\n   {y} = {l['sy']:.4g}*[{l['text']}]")
