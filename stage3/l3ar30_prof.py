"""AR30 pre-contract diagnostic: aggregate session profiles (cProfile, inclusive time) by domain and verdict.
Profiles are matched to rows by (set, process CPU). Usage: python3 l3ar30_prof.py <prof_dir> <runs_dir> <arm>"""
import json, glob, collections, os, sys
P, R, A = sys.argv[1], sys.argv[2], sys.argv[3]
KEYS = ["l3w_worker.py:session", "l3ar4_ss.py:solve", "l3ar4_ss.py:search_candidates", "l3w_worker.py:fit_c2_goal",
        "l3s6_axiom.py:invent_constants", "l3ar4_ss.py:exact_candidates", "l3ar4_ss.py:vs_fragment", "l3s6_axiom.py:fit_K",
        "l3s11_axiom.py:fit_L1", "l3s4_axiom.py:least_model", "l3facts.py:__call__", "l3ar4_ss.py:revise", "l3ar4_ss.py:lc_candidates"]
rows = {}
for f in glob.glob(f"{R}/*_{A}.json"):
    s = os.path.basename(f).split("_")[0]
    for e in json.load(open(f)):
        rows[(s, e.get("process_cpu"))] = e
agg = collections.defaultdict(collections.Counter); miss = 0
for f in glob.glob(f"{P}/*/*.json"):
    s = f.split("/")[-2]; d = json.load(open(f))
    e = rows.get((s, d["cpu"]))
    if e is None:
        miss += 1; continue
    m = {k: ct for k, nc, tt, ct in d["profile"]}
    for g in ((e["domain"], e["verdict"]), ("ALL", e["verdict"]), ("ALL", "ALL")):
        for k in KEYS:
            agg[g][k] += m.get(k, 0)
        agg[g]["n"] += 1
out = {f"{a}|{b}": {k.split(":")[-1]: round(v, 1) for k, v in c.items()} for (a, b), c in sorted(agg.items())}
out["unmatched"] = miss
json.dump(out, open(os.path.join(P, "..", "profile_summary.json"), "w"), indent=1)
for k, v in out.items():
    print(k, v)
