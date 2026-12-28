"""records over time: the law and the system are both found; the one that predicted hidden and later TRAINING rows better is kept (nothing hidden from training is looked at). python3 choose.py [law method] [system method]"""
import json,glob,sys,numpy as np; A,B=(sys.argv[1:]+["p3","p3s"])[:2]; W={}
for part in("random","edge"):
    print(part)
    for f in sorted(glob.glob(f"run/cmp_{B}_*_60_*.json")):
        s=json.load(open(f)); l=json.load(open(f.replace(f"cmp_{B}_",f"cmp_{A}_"))); a,b=l[part],s[part]; g=lambda z:np.log(z["hidden"]+1e-9)+np.log((z["beyond"] or z["hidden"])+1e-9); pick="system" if g(b)<g(a) else "law"; t=(a if pick=="law" else b)["test"]; W.setdefault((s["table"],part),[]).append(t); print(f"  {s['table']:16s} seed {s['seed']} law {a['test']:.3f} system {b['test']:.3f} -> {pick:6s} {t:.3f} {'right' if t==min(a['test'],b['test']) else 'wrong'}")
json.dump({f"{k[0]}|{k[1]}":float(np.median(v)) for k,v in W.items()},open(f"run/chosen_{A}_{B}.json","w"))
