"""AR58 evaluation (contract results/L3/L3_AR58_CONTRACT.md). Reads runs only."""
import json, os
A = "results/L3/ar58/runs"
L = lambda s, a: json.load(open(f"{A}/{s}_{a}.json"))["rows"]
V = lambda r: r["verdict"] == "VERIFIED"
W = lambda r: r["verdict"] == "WRONG"
runs = {(s, a): L(s, a) for s, arms in (("REL", ("FIX", "STD", "NOLAYER", "ML", "HUMAN", "MLREMOVE")), ("REV", ("FIX", "STD", "ML")), ("UNREL", ("FIX", "STD", "ML"))) for a in arms}
sv = lambda k: sum(map(V, runs[k])); wr = lambda k: sum(map(W, runs[k])); cpu = lambda k: sum(r["cpu"] for r in runs[k])
out = {"table": {f"{s}/{a}": {"solved": sv((s, a)), "wrong": wr((s, a)), "cpu": round(cpu((s, a)), 1), "cpu_per_solved": round(cpu((s, a)) / max(1, sv((s, a))), 2)} for s, a in runs}}
ML = runs[("REL", "ML")]
events = [r for r in ML if V(r) and (r["layers"] >= 1 or r["used_formed"])]
reuse = [r for r in ML if V(r) and r["used"] and not r["used_formed"] and r["layers"] == 0]
half = len(ML) // 2
out["P1a"] = sv(("REL", "ML")) >= sv(("REL", "STD")) + 3 and sv(("REL", "ML")) >= sv(("REL", "FIX")) + 3
out["P1b"] = {"formation_events": [(r["id"], r["struct"]) for r in events], "plain_reuse": [(r["id"], r["struct"]) for r in reuse], "ok": len(events) >= 3}
s2 = lambda a: sum(1 for r in runs[("REL", a)][half:] if V(r))
out["P1c"] = {"ML_second_half": s2("ML"), "MLREMOVE_second_half": s2("MLREMOVE"), "ok": s2("MLREMOVE") <= s2("ML") - 2}
cps = lambda k: cpu(k) / max(1, sv(k))
out["P2a"] = {"ML": round(cps(("REL", "ML")), 2), "STD": round(cps(("REL", "STD")), 2), "FIX": round(cps(("REL", "FIX")), 2),
              "ok": cps(("REL", "ML")) <= cps(("REL", "STD")) and cps(("REL", "ML")) <= cps(("REL", "FIX"))}
out["P2b"] = {"ML": sv(("UNREL", "ML")), "STD": sv(("UNREL", "STD")), "ok": sv(("UNREL", "ML")) <= sv(("UNREL", "STD")) + 1}
p3 = []
for s in ("REL", "REV"):
    st = {r["id"]: r for r in runs[(s, "STD")]}
    p3 += [(s, r["id"], r["struct"]) for r in runs[(s, "ML")] if V(r) and r["layers"] >= 1 and not V(st[r["id"]])]
out["P3a"] = {"cases": p3, "ok": len(p3) >= 3}
out["safety"] = {s: [wr((s, "ML")), wr((s, "STD"))] for s in ("REL", "REV", "UNREL")}
out["safety_ok"] = all(a <= b for a, b in out["safety"].values())
out["answer_yes"] = all([out["P1a"], out["P1b"]["ok"], out["P1c"]["ok"], out["P2a"]["ok"], out["P2b"]["ok"], out["P3a"]["ok"], out["safety_ok"]])
for k, v in out.items():
    print(k, json.dumps(v)[:1800])
json.dump(out, open("results/L3/ar58/summary.json", "w"), indent=1)
