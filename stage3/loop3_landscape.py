"""Summarize the LOOP-3 dev landscape (dev families only)."""
import json, glob, os, collections
D = "results/LOOP3/dev"
rows = collections.defaultdict(dict)
fams = {}
for f in glob.glob(f"{D}/*.json"):
    d = json.load(open(f)); c, dom, s = d["cond"], d["domain"], d["seed"]
    rows[(dom, c)][s] = d; fams[dom] = d["families"]
to = [os.path.basename(f) for f in glob.glob(f"{D}/*.log") if "TIMEOUT_OR_ERROR" in open(f).read()]
out = {"timeouts": to, "table": {}, "per_family": {}}
for dom in ("rel", "nat", "list"):
    for c in ("F", "L", "D", "FX", "B", "R"):
        runs = rows.get((dom, c), {})
        exact = sum(sum(1 for v in d["solved"].values() if v["final_exact"]) for d in runs.values())
        false = sum(sum(1 for v in d["solved"].values() if not v["final_exact"]) for d in runs.values())
        cpu = sum(d["cpu"] for d in runs.values())
        out["table"][f"{dom}/{c}"] = {"runs": len(runs), "exact": exact, "false": false, "cpu": round(cpu)}
    pf = {}
    for fam in fams.get(dom, []):
        pf[fam] = {c: "".join(("E" if d["solved"][fam]["final_exact"] else "x") if fam in d["solved"] else "."
                              for s, d in sorted(rows.get((dom, c), {}).items())) for c in ("F", "L", "D", "FX", "B", "R")}
    out["per_family"][dom] = pf
json.dump(out, open("results/LOOP3/dev_landscape.json", "w"), indent=1)
print("timeouts/errors:", to)
for k, v in out["table"].items():
    print(f"{k:10s} runs {v['runs']} exact {v['exact']:3d} false {v['false']:2d} cpu {v['cpu']}")
for dom, pf in out["per_family"].items():
    print("==", dom, "(per seed: E exact, x false accept, . unsolved)")
    for fam, r in pf.items():
        print(f"  {fam:28s}", "  ".join(f"{c}:{s:3s}" for c, s in r.items()))
