"""The only place where hidden answers are read. python3 judge.py <data> <base out> <second outs...>"""
import sys,json; from parts import tasks
T,J=tasks(sys.argv[1]); B=json.load(open(sys.argv[2])); tp=lambda p:[tuple(z) if z is not None else None for z in p]; f=lambda r,n:None if r["pred"] is None else tp(r["pred"])==J[n]
b={n:f(B[n],n) for n in B}; print("first pass: right",sum(v is True for v in b.values()),"wrong",sum(v is False for v in b.values()),"open",sum(v is None for v in b.values()),"cpu",round(sum(r["cpu"] for r in B.values())))
for p in sys.argv[3:]:
    O=json.load(open(p)); v={n:f(r,n) for n,r in O["rows"].items()}; print(f"{O['arm']:22s} asked {len(v)} | new right",sum(z is True for z in v.values()),sorted(n for n in v if v[n]),"| wrong",sorted(n for n in v if v[n] is False),"| silent for a conflict",sum(bool(r["why"]) for r in O["rows"].values()),"| cpu",round(sum(r["cpu"] for r in O["rows"].values())),"+ learning",O["learn"],"| laws kept",O["memory"],"->",O.get("kept_after"),"of them parts of open questions",O.get("parts_kept"))
    if "-v" in sys.argv[0:1] or len(sys.argv)<8:
        for n in v:
            r=O["rows"][n]
            if r["law"]: print("    ",n,v[n],r["how"],r["bits"],r["law"][:170],"| "+(r["law2"] or "")[:90] if r["law2"] else "")
