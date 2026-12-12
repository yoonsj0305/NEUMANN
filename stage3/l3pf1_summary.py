"""PF1 summary: checks F1-F4 (contract) over all preflight files."""
import glob, json
from collections import defaultdict
HASH = "0b829406865827e89047a6d958ed501c7f2916b686dcc8cddc6f1040ca6972aa"
runs = []
for f in sorted(glob.glob("results/L3/pf1/pf1_*.json")):
    d = json.load(open(f))
    for r in d["runs"]:
        r["domain"] = d["domain"]; runs.append(r)
F1 = all(r["hash_before"] == HASH and r["hash_after"] == HASH for r in runs)
wrong = defaultdict(int); tab = defaultdict(lambda: defaultdict(float))
for r in runs:
    for row in r["rows"]:
        if row["outcome"] == "WRONG":
            wrong[r["arm"]] += 1
        t = tab[(r["arm"], r["gen"])]
        t["verified"] += row["outcome"] == "VERIFIED"; t["unknown_deferred"] += row["status"] == "UNKNOWN(knowledge deferred)"
        for k in ("learn_cpu", "select_cpu", "execute_cpu", "verify_cpu"):
            t[k] += row[k]
        t["uses_library"] += row["uses_library"]; t["uses_wrong"] += row["uses_wrong"]
    tab[(r["arm"], r["gen"])]["library_in"] += r["library_in"]; tab[(r["arm"], r["gen"])]["wrong_in"] += r["wrong_in"]
    tab[(r["arm"], r["gen"])]["library_bytes"] += r["library_bytes"]
F3 = all(r["rc"] == 0 and r["denied"] == 0 and (r["child_maxrss_mb"] or 0) <= 2048 for r in runs)
out = {"F1 code fixed": F1, "F2 WRONG 0 per arm": dict({a: wrong.get(a, 0) for a in ("U0", "U1", "D", "U1+W", "D+W")}),
       "F3 rc 0, denied 0, RSS <= 2 GiB": F3, "max_child_rss_mb": max(r["child_maxrss_mb"] or 0 for r in runs),
       "sessions": len(runs), "domains": sorted({r["domain"] for r in runs}),
       "table": {f"{a}|g{g}": {k: round(v, 1) for k, v in t.items()} for (a, g), t in sorted(tab.items())},
       "totals": {a: {k: round(sum(tab[(a, g)][k] for g in (1, 2, 3)), 1) for k in ("verified", "learn_cpu", "select_cpu", "execute_cpu", "verify_cpu", "uses_library", "uses_wrong", "unknown_deferred")}
                  for a in ("U0", "U1", "D", "U1+W", "D+W")}}
json.dump(out, open("results/L3/pf1/summary.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "table"}, indent=1))
