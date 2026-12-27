"""ADDM summary (2026-12-05): per run and phase, solved (OOD >= 0.99 on every bin), task CPU, phase CPU, how found,
transfer provenance. usage: python addm_summary.py out.json tag1 tag2 ...   (tags as given to chain2 --tag)"""
import sys
import json
import glob

out, tags = sys.argv[1], sys.argv[2:]
res = {}
for tag in tags:
    f = glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")
    if not f:
        res[tag] = None
        continue
    r = json.load(open(f[0]))
    proc = None
    try:
        for line in open(f"/tmp/{tag}.log"):
            if line.startswith("PEAK_RSS_MB"):
                v = line.split()
                proc = {"peak_rss_mb": float(v[1]), "wall_s": float(v[3]), "proc_cpu_s": float(v[5])}
    except FileNotFoundError:
        pass
    phases = {}
    for spec, names in r["phases"]:
        dom = spec.split(":")[0]
        ph = {"tasks": len(names), "solved": 0, "false_accept": 0, "task_cpu": 0.0, "phase_cpu": r["phase_cpu"].get(spec),
              "found_by": {}, "transfer_solutions": 0, "transfer_other_domain": 0, "pure_transfer": [], "impossible": 0, "unknown": 0,
              "cpu_solved": []}
        for n in names:
            ph["task_cpu"] += r["task_cpu"].get(n, 0.0)
            st = r["disc_status"].get(n, {})
            if n in r["solved"]:
                s = r["solved"][n]
                if min(s["judge"].values()) >= 0.99:
                    ph["solved"] += 1
                    ph["cpu_solved"].append(r["task_cpu"].get(n, 0.0))
                else:
                    ph["false_accept"] += 1
                fb = (st.get("strategy") or {}).get("found_by", s.get("how"))
                ph["found_by"][fb] = ph["found_by"].get(fb, 0) + 1
                src = st.get("transfer_from") or []
                if src:
                    ph["transfer_solutions"] += 1
                    if any(d != dom for d in src):
                        ph["transfer_other_domain"] += 1
                    strat = st.get("strategy") or {}
                    if fb == "learned" and strat.get("transforms") and dom not in src:
                        ph["pure_transfer"].append([n, strat["transforms"], strat["inducer"], src])
            elif st.get("status") == "IMPOSSIBLE":
                ph["impossible"] += 1
            else:
                ph["unknown"] += 1
        ph["task_cpu"] = round(ph["task_cpu"], 3)
        ph["solved_by_budget"] = {str(b): sum(c <= b for c in ph["cpu_solved"]) for b in (0.3, 1, 3, 10, 20)}
        del ph["cpu_solved"]
        phases[spec] = ph
    res[tag] = {"process": proc, "phases": phases}
json.dump(res, open(out, "w"), indent=1)
for tag, v in res.items():
    if v is None:
        print(tag, "missing"); continue
    for spec, ph in v["phases"].items():
        print(f"{tag:14s} {spec:12s} solved {ph['solved']:2d}/{ph['tasks']} task {ph['task_cpu']:8.2f} phase {ph['phase_cpu']} "
              f"by {ph['found_by']} xfer {ph['transfer_other_domain']} pure {len(ph['pure_transfer'])} budget {ph['solved_by_budget']} fa {ph['false_accept']}")
    print(f"{'':14s} process {v['process']}")
