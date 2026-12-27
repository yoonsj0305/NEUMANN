"""AR21 evaluation: C16 preservation (C21FB / C21FIRST vs C16, same deployment), X21 by kind, structure sharing."""
import json, os, collections, sys
D = "results/L3/ar21/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]


def load(s, a):
    p = f"{D}/{s}_{a}.json"
    return {(e["name"], e["generation"]): e for e in json.load(open(p))} if os.path.exists(p) else None


out = {"preservation": {}, "X21": {}}
for arm in ("C21FB", "C21FIRST"):
    tot = collections.Counter(); ch = []
    for s in SETS:
        a, b = load(s, "C16"), load(s, arm)
        if a is None or b is None:
            continue
        tot["sets"] += 1
        for k in a:
            x, y = a[k], b[k]
            tot["n"] += 1; tot["cert_C16"] += x["verdict"] == "VERIFIED"; tot[f"cert_{arm}"] += y["verdict"] == "VERIFIED"
            tot["wrong_C16"] += x["verdict"] == "WRONG"; tot[f"wrong_{arm}"] += y["verdict"] == "WRONG"
            tot["cpu_C16"] += x["worker_task_cpu"] or 0; tot[f"cpu_{arm}"] += y["worker_task_cpu"] or 0
            tot["struct_accepted"] += bool((y.get("struct") or {}).get("accepted"))
            tot["struct_called"] += y.get("struct") is not None
            tot["struct_cpu"] += (y.get("struct") or {}).get("cpu", 0) or 0
            if x["verdict"] != y["verdict"]:
                ch.append([s, k[0], k[1], x["verdict"], y["verdict"], (y.get("spec") or {}).get("form")])
                tot["lost_cert"] += x["verdict"] == "VERIFIED" and y["verdict"] != "VERIFIED"
                tot["extra_wrong"] += y["verdict"] == "WRONG" and x["verdict"] != "WRONG"
                tot["new_cert"] += y["verdict"] == "VERIFIED" and x["verdict"] != "VERIFIED"
    out["preservation"][arm] = {"totals": {k: round(v, 2) if isinstance(v, float) else v for k, v in tot.items()}, "changes": ch}
for arm in ("C16", "C21FB", "C21FIRST"):
    d = load("X21", arm)
    if d is None:
        continue
    by = collections.defaultdict(collections.Counter)
    for e in d.values():
        kind = e["name"].split("-", 2)[2]
        c = by[kind]
        c["n"] += 1; c[e["verdict"]] += 1
        st = e.get("struct") or {}
        c["struct_accepted"] += bool(st.get("accepted"))
        c["struct_wrong"] += bool(st.get("accepted")) and e["verdict"] == "WRONG"
        c["queries"] += e["queries"]; c["cpu"] += e["worker_task_cpu"] or 0
        if st.get("stats"):
            c["structure_computed"] += st["stats"].get("structure_computed", 0); c["structure_loaded"] += st["stats"].get("structure_loaded", 0)
            c["aut_computations"] += st["stats"].get("aut_computations", 0)
        for g, rep in (st.get("reps") or {}).items():
            c[f"rep:{g}={rep}"] += 1
    out["X21"][arm] = {k: dict(v) for k, v in sorted(by.items())}
json.dump(out, open("results/L3/ar21/summary.json", "w"), indent=1, default=str)
print(json.dumps(out["preservation"], indent=0, default=str)[:3000])
for arm, d in out["X21"].items():
    print("==", arm)
    for k, v in d.items():
        print("  ", k, {x: y for x, y in v.items() if not x.startswith("rep:")})
print({k: v for k, v in out["X21"].get("C21FIRST", {}).get("rel-EQ-FREE", {}).items() if k.startswith("rep:")},
      {k: v for k, v in out["X21"].get("C21FIRST", {}).get("list-HOM", {}).items() if k.startswith("rep:")},
      {k: v for k, v in out["X21"].get("C21FIRST", {}).get("nat-HOM", {}).items() if k.startswith("rep:")})
