"""Counting only, stored list runs (already used 200 external tasks). What the finished answers of the existing parts give together, and what is left for anything else."""
import json,glob,os; H=os.path.dirname(os.path.abspath(__file__))+"/../.."; os.chdir(H)
def arm(files,name=None):
    s=set(); n=0; cpu=0
    for f in files:
        for l in open(f):
            r=json.loads(l)
            if name and r["arm"]!=name: continue
            n+=1; cpu+=r["cpu"]; s|={r["id"]} if r["v"]=="right" or r["v"] in(1,True,"V","ok") else set()
    return s,n,round(cpu)
X=glob.glob("mid1/run1/X.*.jsonl"); print("labels",{json.loads(l)["v"] for f in X for l in open(f)},{json.loads(l)["arm"] for f in X for l in open(f)})
G=arm(X,"X"); C=arm(glob.glob("mid1/run1/C.*.jsonl")); h=arm(glob.glob("mid1/run1/H.*.jsonl")); G80=arm(glob.glob("mid1/run1/G80.*.jsonl"))
print("table with demand, 5 s",len(G[0]),G[1:],"| table searched whole",len(C[0]),C[1:],"| human columns",len(h[0]),h[1:],"| demand 80 s, the 81",len(G80[0]),G80[1:])
R={}
for a in("FIX","STD","RES","RES_RETAIN"):
    d=json.load(open(f"results/L3/ar59/lruns/eval_{a}.json")); r=d if isinstance(d,list) else d.get("rows") or d.get("tasks") or d.get("results"); r=list(r.values()) if isinstance(r,dict) else r
    if a=="FIX": print("record keys",sorted(r[0].keys())[:12] if isinstance(r[0],dict) else r[0])
    R[a]={z.get("id") or z.get("task") or z.get("name") for z in r if z.get("v") in("right","VERIFIED",True) or z.get("verdict") in("VERIFIED","right") or z.get("ok") is True or z.get("status")=="VERIFIED" or z.get("solved") is True}
print({a:len(s) for a,s in R.items()}); E=set().union(*R.values()); A=G[0]|G80[0]; print("table arms",len(A),"| old engine arms",len(E),"| together",len(A|E),"| only the old engine",len(E-A),"| only the table",len(A-E),"| neither",200-len(A|E),"| of them opened by human columns",len(h[0]-A-E))
