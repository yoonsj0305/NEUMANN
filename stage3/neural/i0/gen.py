"""python3 gen.py <folder> <first> <last> <prefix>: writes the self-made worlds. CPU seconds are printed"""
import sys,os,time
from selfworld import *
D,a,b,pre=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; os.makedirs(D,exist_ok=True); P=Peeler(); bank=[]; made=marked=none=0
for s in range(a-8,b):                      # the first eight only fill the bank of foreign laws
    d=labelled(P,f"{pre}{s}",bank)
    if d is None or s<a or len(d["own"])<200 or d["own"].max()>=18: continue
    np.savez(f"{D}/{pre}{s}.npz",pf=d["pf"],place=d["place"],row=d["row"].astype(np.uint16),ent=d["ent"].astype(np.uint16),glob=d["glob"],own=d["own"].astype(np.uint8),pairs=d["pairs"].astype(np.uint16),y=d["y"]); made+=1; marked+=len(set(d["y"].tolist())-{0}); none+=not d["y"].any()
print("worlds",made,"hidden laws marked",marked,"worlds with nothing marked",none,"CPU",round(time.process_time()),flush=True)
