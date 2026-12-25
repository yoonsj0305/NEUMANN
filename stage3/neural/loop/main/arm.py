"""compare.py unchanged, on a new world: only the place where the base's stopping point is read is replaced.  python3 arm.py <arm> <k> <cpu> <folder>"""
import sys,os,json,runpy; HM=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HM+"/.."); import loop as Lp; from loop import *
def fresh(k):
    b=json.load(open(f"{D}/B_w{k}.json")); seed=b["seed"]; C,hid=G.make_world(seed,"latent"); po=b["posed"]; T=[{a:v for a,v in G.make_task(C[i][2],hid,f"{seed}:{i}").items() if a!="final"} for i in po]; rp=random.Random(f"{seed}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]
    w=World(lambda i,x:G.safe(C[po[i]][2],x,hid),T,{},[],Q,1000+k); w.beh=None
    for h in b["hist"]:
        for i in h["solved_now"]: p=TREE(b["solved"][str(i)]["prog"]); w.solved[po.index(i)]=p; keep(w,p)
    w.start=set(w.solved); return w
D=os.path.abspath(sys.argv[4]); sys.argv[4]=D; Lp.five=fresh; sys.argv[0]="compare.py"; runpy.run_path(HM+"/../compare.py",run_name="__main__")
