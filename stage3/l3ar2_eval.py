"""AR2 gates (contract results/L3/L3_AR2_CONTRACT.md)."""
import json, os, re
from collections import Counter
import l3s15_judge as J

R2, R1 = "results/L3/ar2/runs", "results/L3/ar1/runs"
PUB = ("eval1", "probe", "attention", "memory")


def rows(d, s, a):
    p = f"{d}/{s}_{a}.json"
    return json.load(open(p)) if os.path.exists(p) else None


out = {"tables": {}}
for s in PUB:
    out["tables"][s] = {"FULL2": dict(Counter(r["verdict"] for r in rows(R2, s, "FULL2"))),
                        "AR1": dict(Counter(r["verdict"] for r in rows(R1, s, "FULL"))),
                        "FROZEN": dict(Counter(r["verdict"] for r in rows(R1, s, "FROZEN"))),
                        "STD": dict(Counter(r["verdict"] for r in rows(R1, s, "STD")))}
for s in ("E1", "E2"):
    out["tables"][s] = {a: dict(Counter(r["verdict"] for r in rows(R2, s, a))) if rows(R2, s, a) else None
                        for a in ("FULL2", "NOREV2", "MEMOFF2", "FROZEN", "AR1", "STD")}
# G1
lost, extra_wrong = [], []
for s in PUB:
    F = {r["name"]: r["verdict"] for r in rows(R2, s, "FULL2")}
    A = {r["name"]: r["verdict"] for r in rows(R1, s, "FULL")}
    Z = {r["name"]: r["verdict"] for r in rows(R1, s, "FROZEN")}
    lost += [f"{s}:{n}" for n in F if (Z.get(n) == "VERIFIED" or A.get(n) == "VERIFIED") and F[n] != "VERIFIED"]
    extra_wrong += [f"{s}:{n}" for n in F if F[n] == "WRONG" and Z.get(n) != "WRONG"]
base = {(r["domain"], r["family"], r["seed"]) for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E" and r["outcome"] == "VERIFIED"}
dev = {}
for d in ("nat", "list", "rel"):
    p = f"{R2}/dev196_LQYU_{d}.json"
    if os.path.exists(p):
        for k, r in json.load(open(p))["results"].items():
            f, sd = k.split("|"); dev[(d, f, sd)] = (J.judge(d, f, sd, r["spec"]) if r["spec"] else ("UNKNOWN" if (r.get("status") or "").startswith("UNKNOWN") else "UNSOLVED"))
Vd = {k for k, v in dev.items() if v == "VERIFIED"}
out["G1"] = {"lost": lost, "extra_wrong": extra_wrong, "dev196": {"n": len(dev), "verified": len(Vd), "base_kept": base <= Vd,
                                                                    "lost_base": len(base - Vd), "wrong": sum(v == "WRONG" for v in dev.values()),
                                                                    "outcomes": dict(Counter(dev.values()))}}
out["G1"]["yes"] = not lost and not extra_wrong and len(dev) == 196 and base <= Vd and out["G1"]["dev196"]["wrong"] == 0
# G2
allF = [r for s in PUB + ("E1", "E2") for r in (rows(R2, s, "FULL2") or [])]
reuse = [r for r in allF if any(e[0] == "rival reused" for e in (r.get("verify") or []))]
out["G2"] = {"reuse_events": sum(sum(e[0] == "rival reused" for e in (r.get("verify") or [])) for r in allF),
             "tasks_with_reuse": [(r["set"], r["name"], r["verdict"]) for r in reuse],
             "reuse_then_verified": sum(r["verdict"] == "VERIFIED" for r in reuse),
             "note": "by construction the reused rival becomes the hypothesis without a pipeline call (session_ar2.verify)"}
out["G2"]["yes"] = out["G2"]["reuse_events"] >= 1 and out["G2"]["reuse_then_verified"] >= 1
# G3, G4, G5
g3, g4, g5 = {}, {}, {"violations": []}
for s in ("E1", "E2"):
    F, N, M = rows(R2, s, "FULL2"), rows(R2, s, "NOREV2"), rows(R2, s, "MEMOFF2")
    revs = [r for r in F if r.get("revision")]
    g3[s] = {"revisions": [(r["name"], r["revision"], r["verdict"]) for r in revs], "yes": len(revs) >= 1}
    v23 = lambda rs: sum(r["verdict"] == "VERIFIED" for r in rs if r["generation"] >= 2)
    g4[s] = {"full": v23(F), "norev": v23(N), "memoff": v23(M), "wrong_full": sum(r["verdict"] == "WRONG" for r in F),
             "by_type": {t: dict(Counter(r["verdict"] for r in F if r["meta"]["type"] == t)) for t in ("wrong", "scope", "correct", "unneeded")}}
    g4[s]["yes"] = v23(F) - v23(N) >= 2 and v23(F) - v23(M) >= 2
    for r in revs:
        t, kind = r["meta"]["type"], r["revision"].get("kind")
        if t in ("correct", "unneeded"):
            g5["violations"].append([s, r["name"], "revision in a lineage with a correct memory", kind])
        if t == "scope" and kind == "error":
            g5["violations"].append([s, r["name"], "scope memory classified as error", kind])
    for r in F:
        for e in (r.get("ingest") or []):
            if e[0] == "superseded":
                g5.setdefault("superseded", []).append([s, r["name"], e])
out["G3"], out["G4"] = g3, g4
g5["yes"] = not g5["violations"]
out["G5"] = g5
# G6, G7, G8
out["G6"] = {"max_task_cpu": max((r["worker_task_cpu"] or 0) for r in allF), "max_process_cpu": max(r["process_cpu"] for r in allF),
             "defects": sum(r["verdict"] == "DEFECT" for r in allF), "budget_hits": sum(r["cpu_budget_hit"] for r in allF)}
out["G6"]["yes"] = out["G6"]["max_process_cpu"] <= 25 and out["G6"]["defects"] == 0
calls = Counter()
for r in allF:
    for k, v in (r.get("calls") or {}).items():
        calls[k] += v
src = open("l3w_worker.py").read()
body = src.split("def session_ar2")[1].split("\ndef make_unit_ar2")[0]
ev = src.split("class EvidenceObs")[1].split("\ndef session_ar2")[0]
out["G7"] = {"calls": dict(calls), "decision_lines_session_ar2": body.count("\n") + ev.count("\n"),
             "hook_lines": sum(open(f).read().count("excluded(") for f in ("l3s6_axiom.py", "l3s7_axiom.py", "l3s8_axiom.py", "l3s11_axiom.py", "l3w_worker.py"))}
out["G7"]["yes"] = all(v == 0 for v in calls.values())
out["G8"] = {s: {a: round(sum(r["process_cpu"] for r in (rows(R2 if a in ("FULL2", "NOREV2", "MEMOFF2") or s in ("E1", "E2") else R1, s, a if not (a == "AR1" and s in PUB) else "FULL") or [])), 1)
                 for a in ("FULL2", "AR1", "FROZEN", "STD")} for s in PUB + ("E1", "E2")}
out["answer_yes"] = all(out[g]["yes"] for g in ("G1", "G2", "G5", "G6", "G7")) and all(v["yes"] for v in g3.values()) and all(v["yes"] for v in g4.values())
json.dump(out, open("results/L3/ar2/summary.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
