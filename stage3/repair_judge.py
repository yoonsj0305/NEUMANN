"""REPAIR verdict against REPAIR_PREREG.md. usage: python repair_judge.py out.json"""
import sys
import json
import glob

INVENT_SOLVED = {"del_duplicate_string", "del_reverse_string", "del_binary_addition", "del_binary_multiplication"}


def load(tag):
    f = glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")
    return json.load(open(f[0])) if f else None


def proc(tag):
    try:
        for line in open(f"results/CHAIN/LOG_{tag}.stdout.log"):
            if line.startswith("PEAK_RSS_MB"):
                v = line.split()
                return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}
    except FileNotFoundError:
        return None


def ok(s):
    return min(s["judge"].values()) >= 0.99


def phases(tag):
    r = load(tag)
    if r is None:
        return None
    out = {}
    for spec, names in r["phases"]:
        dom = spec.split(":")[0]
        ph = {"solved": [], "false_accept": [], "task_cpu": round(sum(r["task_cpu"].get(n, 0.0) for n in names), 2),
              "unsolved_cpu": round(sum(r["task_cpu"].get(n, 0.0) for n in names if n not in r["solved"]), 2),
              "rule_used": [], "phase_cpu": r["phase_cpu"].get(spec)}
        for n in names:
            if n in r["solved"]:
                if ok(r["solved"][n]):
                    ph["solved"].append(n)
                    tr = (r["disc_status"].get(n, {}).get("strategy") or {}).get("transforms") or []
                    if any(t[0] in ("FLAT", "LASTOF") for t in tr):
                        ph["rule_used"].append([n, tr])
                else:
                    ph["false_accept"].append(n)
        out[dom] = ph
    return {"phases": out, "process": proc(tag), "rules": [m for m in r.get("methods", []) if m.get("rule")],
            "inducer_props": r.get("inducer_props"), "fail_certs": r.get("fail_certs"), "amnesia": r.get("amnesia")}


def from_partial(tag, base_tag):
    """a control run whose solving finished but whose final OOD judging died (MemoryError): count from the partial
    record (accepted programs per phase, no judge), with the phase lists of the same stream's REP run"""
    p = json.load(open(f"results/CHAIN/partial_admit1_order11{tag}.json"))["solved"]
    base = load(base_tag)
    out = {}
    for spec, names in base["phases"]:
        out[spec.split(":")[0]] = {"solved": [n for n in names if n in p], "false_accept": [], "rule_used": [],
                                   "task_cpu": None, "judge": "not run (MemoryError in final judging)"}
    return {"phases": out, "process": proc(tag), "from_partial": True}


R = {f"{c}_{X}": phases(f"REP_{c}2_{X}" if c == "amnesia" else f"REP_{c}_{X}") for c in ("rep", "norep", "amnesia") for X in "vw"}
R["delonly"] = phases("REP_delonly")
for X in "vw":
    if R[f"amnesia_{X}"] is None:
        R[f"amnesia_{X}"] = from_partial(f"REP_amnesia2_{X}", f"REP_rep_{X}")
crit = {}
extra = {X: sorted(set(R[f"rep_{X}"]["phases"]["del"]["solved"]) - INVENT_SOLVED) for X in "vw"}
crit["1_external_3_more"] = all(len(v) >= 3 for v in extra.values())
crit["2_fin_rule_reuse"] = all(len(R[f"rep_{X}"]["phases"]["fin"]["rule_used"]) >= 8 for X in "vw")
crit["2_amnesia_drop"] = all(len(R[f"amnesia_{X}"]["phases"]["fin"]["solved"]) <= len(R[f"rep_{X}"]["phases"]["fin"]["solved"]) - 6
                             for X in "vw")
crit["3_norep_no_gain"] = all(len(R[f"norep_{X}"]["phases"]["del"]["solved"]) <= 4 for X in "vw")
fa = sum(len(ph["false_accept"]) for v in R.values() if v for ph in v["phases"].values())
crit["4_no_false_accept"] = fa == 0
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오", "external_extra": extra, "false_accepts": fa,
       "runs": R}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({"criteria": crit, "answer": out["answer"], "external_extra": extra}, indent=1))
for k, v in R.items():
    if v:
        print(k, {d: (len(ph["solved"]), ph["task_cpu"], len(ph["rule_used"])) for d, ph in v["phases"].items()}, v["process"], "partial" if v.get("from_partial") else "")
