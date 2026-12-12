"""INVENT verdict against INVENT_PREREG.md. usage: python invent_judge.py out.json"""
import sys
import json
import glob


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


def phase(r, dom):
    for spec, names in r["phases"]:
        if spec.split(":")[0] == dom:
            return spec, names
    return None, []


def stat(tag, dom):
    r = load(tag)
    if r is None:
        return None
    spec, names = phase(r, dom)
    o = {"tasks": len(names), "solved": 0, "false_accept": 0, "task_cpu": 0.0, "phase_cpu": r["phase_cpu"].get(spec),
         "foreign_method": [], "process": proc(tag), "solved_names": []}
    for n in names:
        o["task_cpu"] += r["task_cpu"].get(n, 0.0)
        if n in r["solved"]:
            if ok(r["solved"][n]):
                o["solved"] += 1
                o["solved_names"].append(n)
                mu = r["disc_status"].get(n, {}).get("methods_used") or []
                if any(m[3] not in (dom, "?") for m in mu):
                    o["foreign_method"].append([n, r["solved"][n]["expr"][:100], mu])
            else:
                o["false_accept"] += 1
    o["task_cpu"] = round(o["task_cpu"], 3)
    o["methods_invented"] = len(r.get("methods", []))
    return o


R = {}
for X in "tu":
    for T in ("fsm", "rep"):
        R[f"{T}_{X}"] = {c: stat(f"INV_{c}_{T}_{X}", T) for c in ("inv", "noinv", "invT", "disc")}
        r = load(f"INV_L10_{T}_{X}")
        R[f"{T}_{X}"]["L10"] = None if r is None else {
            "solved": sum(ok(s) for s in r["solved"].values()), "false_accept": sum(not ok(s) for s in r["solved"].values()),
            "task_cpu": r["task_cpu_sum"], "process": proc(f"INV_L10_{T}_{X}")}
DEL = {"inv_stream": {X: stat(f"INV_inv_fsm_{X}", "del") for X in "tu"},
       "noinv_stream": {X: stat(f"INV_noinv_fsm_{X}", "del") for X in "tu"},
       "disc_stream": {X: stat(f"INV_disc_fsm_{X}", "del") for X in "tu"},
       "inv_delonly": stat("INV_inv_delonly", "del")}


def tot(c, k="solved"):
    return sum((v[c] or {}).get(k, 0) or 0 for v in R.values())


crit = {}
crit["1_fsm_foreign"] = all(len(R[f"fsm_{X}"]["inv"]["foreign_method"]) >= 6 for X in "tu")
crit["1_rep_foreign"] = all(len(R[f"rep_{X}"]["inv"]["foreign_method"]) >= 3 for X in "tu")
crit["2_vs_noinv"] = tot("inv") >= tot("noinv") + 20
crit["2_vs_invT"] = tot("inv") >= tot("invT") + 10
crit["3_vs_human_grammar"] = tot("inv") >= tot("disc") - 4
fa = sum(tot(c, "false_accept") for c in ("inv", "noinv", "invT", "disc"))
fa += sum((d or {}).get("false_accept", 0) for k in ("inv_stream", "noinv_stream", "disc_stream") for d in DEL[k].values())
fa += (DEL["inv_delonly"] or {}).get("false_accept", 0)
crit["4_no_false_accept"] = fa == 0
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오",
       "totals": {c: {"solved": tot(c), "task_cpu": round(tot(c, "task_cpu"), 2)} for c in ("inv", "noinv", "invT", "disc", "L10")},
       "pairs": R, "deletang": DEL, "false_accepts": fa}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({"criteria": crit, "answer": out["answer"], "totals": out["totals"], "false_accepts": fa}, indent=1))
for k, v in R.items():
    print(k, {c: (None if v[c] is None else (v[c]["solved"], v[c]["task_cpu"], len(v[c].get("foreign_method", [])), (v[c]["process"] or {}).get("proc_cpu_s"))) for c in v})
for k, v in DEL.items():
    print("del", k, v if not isinstance(v, dict) or "solved" in (v or {}) else {X: (d or {}).get("solved_names") for X, d in v.items()})
