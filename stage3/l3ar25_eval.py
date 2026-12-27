"""AR25 evaluation (contract results/L3/L3_AR25_CONTRACT.md)."""
import json, os, collections
import l3ar25_domain as D
R21, R23, R24, R = "results/L3/ar21/runs", "results/L3/ar23/runs", "results/L3/ar24/runs", "results/L3/ar25/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
load = lambda d, s, a: {(e["name"], e["generation"]): e for e in json.load(open(f"{d}/{s}_{a}.json"))}
out = {}
for arm in ("C25", "C25S"):
    loss, gain, neww = [], [], []
    cpu = collections.Counter(); n = collections.Counter()
    for s in SETS:
        a, b = load(R21, s, "C16"), load(R, s, arm)
        for k in a:
            va, vb = a[k]["verdict"], b[k]["verdict"]
            if va == "VERIFIED" and vb != "VERIFIED": loss.append([s, k[0], va, vb, (b[k].get("gate") or {}).get("rejected")])
            if va != "VERIFIED" and vb == "VERIFIED": gain.append([s, k[0], va, vb])
            if vb == "WRONG" and va != "WRONG": neww.append([s, k[0], va, vb])
        for e in b.values():
            cpu[e["verdict"]] += e["worker_task_cpu"] or 0; n[e["verdict"]] += 1
    out[arm + "_12"] = {"loss": loss, "gain": gain, "new_wrong": neww, "n": dict(n), "cpu": {k: round(v, 1) for k, v in cpu.items()},
                        "cpu_total": round(sum(cpu.values()), 1)}
    x = [e for s in ("X21", "X22") for e in load(R, s, arm).values()]
    out[arm + "_X"] = {"verdicts": dict(collections.Counter(e["verdict"] for e in x)), "cpu": round(sum(e["worker_task_cpu"] or 0 for e in x), 1)}
    r24 = load(R, "R24", arm); r22 = load(R24, "R24", "C22")
    out[arm + "_R24"] = {t: {arm: dict(collections.Counter(e["verdict"] for e in r24.values() if e["meta"]["kind"] == t)),
                             "C22": dict(collections.Counter(e["verdict"] for e in r22.values() if e["meta"]["kind"] == t))} for t in "ABC"}
    out[arm + "_R24"]["cpu"] = round(sum(e["worker_task_cpu"] or 0 for e in r24.values()), 1)
    allrows = [e for s in SETS + ["X21", "X22", "R24"] for e in load(R, s, arm).values()]
    adopted = [e for e in allrows if e.get("spec")]
    out[arm + "_gate"] = {"adopted": len(adopted), "without_gate_record": sum(1 for e in adopted if not e.get("gate")),
                          "gate_rejected": sum(1 for e in allrows if (e.get("gate") or {}).get("rejected")),
                          "forms": dict(collections.Counter(e["spec"].get("form") for e in adopted if e["spec"].get("form") in ("FACT", "STRUCT", "STRUCTURE")))}
    dm, ex = D.measure(R, arm, SETS + ["X21", "X22", "R24"])
    out[arm + "_domain"] = dm
probe = {e["name"]: e["verdict"] for e in load(R, "probe", "C25").values() if e["name"] in ("g2a", "g3a")}
out["A_probe"] = probe
json.dump(out, open("results/L3/ar25/summary.json", "w"), indent=1, default=str)
for k, v in out.items(): print(k, v)
