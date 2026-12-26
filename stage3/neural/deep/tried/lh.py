import sys,os; sys.path.insert(0,os.getcwd()); import json
from worlds import *
J=json.load(open("/tmp/d.json"))
for w in("h1","h2"):
    d,M,C,hid=build(w); R=J[f"D_w{w}"]["right"]; print(w,{k:m.parts() for k,m in M.items()}); print("hid",{i:p for i,p in enumerate(hid)}); po=[c for c in C if c[1]]; [print("  ","+" if k in R else " ",k,c[2]) for k,c in enumerate(po)]
