"""KNOWVAL gates (results/L3/KNOWVAL_CONTRACT.md section 10). Any failure: stop, no judgment.
  python3 knowval_gate.py <dev|main> <dir> <reference dir>       reference: runs of l3pc_sep_test (C-4 / C-5 arms)
1 the stream runs equal the recorded engine runs (structure, predictions, work) and the same-state OWN arm equals the stream
2 the engine side opened no hidden terms and no judge file     3 the controls match   4 unknown <= 1 %"""
import glob, json, os, statistics, sys
kind, d, ref = sys.argv[1:4]; bad = []; n = 0; size = sref = tot = 0; dl = []; made = failed = 0; unk = runs = 0; opened = set()
REF = {}
for p in glob.glob(os.path.join(ref, "*.json")):
    x = json.load(open(p))
    for r in x["runs"]: REF[x["stream"], {"C-4": "C2c", "C-5": "C5"}.get(r["arm"], r["arm"]), r["factor"]] = r["tasks"]
files = [p for c in ("C2c", "C5") for p in glob.glob(os.path.join(d, f"*_{c}_*.json")) if "rows" in json.load(open(p))]
for p in files:
    x = json.load(open(p)); k = (x["stream"], x["cfg"], x["factor"]); n += len(x["rows"])
    if x["same_as_engine"] != len(x["rows"]): bad.append((k, "same-state OWN differs from the stream"))
    t = REF.get(k)
    if t is None: bad.append((k, "no reference"))
    elif [[y["id"], y["s"], y["a"], y["p"]] for y in t] != x["engine"]: bad.append((k, "differs from the recorded run"))
    opened |= set(x["opened"]); made += x["gen"]["made"]; failed += x["gen"]["failed"]; unk += x["unknown"]; runs += 6 * len(x["rows"])
    for v in x["items"].values():
        for z in v["shadow"]:
            if z: tot += 1; size += z[0] == v["size"]; sref += z[1] == v["selfref"]; dl.append(z[2] / v["dl"] if v["dl"] else 1.0)
hidden = [o for o in opened if any(w in o for w in ("truth", "judge", "streams.json", "streams59.json", "/oeis"))]; q = statistics.quantiles(dl, n=4)
g = {"files": len(files), "tasks": n, "gate 1 identical": not bad, "gate 1 problems": bad[:10], "gate 2 clean": not hidden, "opened": sorted(opened), "gate 3": size == tot and sref == tot and 0.85 <= statistics.median(dl) <= 1.15,
     "size equal": size / tot, "self-reference equal": sref / tot, "description length ratio quartiles": [round(v, 3) for v in q], "shadows made / failed": [made, failed], "gate 4": unk <= 0.01 * runs, "unknown": unk}
g["all passed"] = g["gate 1 identical"] and g["gate 2 clean"] and g["gate 3"] and g["gate 4"]
print(json.dumps(g, indent=1, ensure_ascii=False)); json.dump(g, open(os.path.join(d, "gates.json"), "w"), indent=1); sys.exit(0 if g["all passed"] else 1)
