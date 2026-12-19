"""ADDM verdict against the pre-registered criteria (ADDM_PREREG.md). usage: python addm_judge.py out.json"""
import sys
import json
import glob
import subprocess

def load(tag):
    f = glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")
    return json.load(open(f[0])) if f else None

def proc(tag):
    try:
        for line in open(f"results/CHAIN/LOG_{tag}.stdout.log"):
            if line.startswith("PEAK_RSS_MB"):
                v = line.split(); return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}
    except FileNotFoundError:
        return None

def ok(s):
    return min(s["judge"].values()) >= 0.99

def phase(r, dom):
    for spec, names in r["phases"]:
        if spec.split(":")[0] == dom:
            return spec, names

def tphase(tag, dom):
    r = load(tag)
    if r is None:
        return None
    spec, names = phase(r, dom)
    out = {"tasks": len(names), "solved": 0, "le1s": 0, "false_accept": 0, "task_cpu": 0.0, "phase_cpu": r["phase_cpu"][spec],
           "pure_transfer": [], "impossible": [], "unknown_no_cause": [], "strategies": []}
    for n in names:
        c = r["task_cpu"].get(n, 0.0); out["task_cpu"] += c
        st = r["disc_status"].get(n, {})
        if n in r["solved"]:
            if ok(r["solved"][n]):
                out["solved"] += 1; out["le1s"] += c <= 1.0
            else:
                out["false_accept"] += 1
            sg = st.get("strategy") or {}
            out["strategies"].append([sorted(map(tuple, sg.get("transforms", []))), sg.get("inducer")])
            src = st.get("transfer_from") or []
            if sg.get("found_by") == "learned" and sg.get("transforms") and src and dom not in src:
                out["pure_transfer"].append([n, sg["transforms"], sg["inducer"], src])
        else:
            if st.get("status") == "IMPOSSIBLE":
                out["impossible"].append(n)
            elif not st.get("cause"):
                out["unknown_no_cause"].append(n)
    out["task_cpu"] = round(out["task_cpu"], 3)
    return out

def l10(tag):
    r = load(tag)
    if r is None:
        return None
    return {"solved": sum(ok(s) for s in r["solved"].values()), "false_accept": sum(not ok(s) for s in r["solved"].values()),
            "task_cpu": r["task_cpu_sum"], "process": proc(tag)}

R = {"pairs": {}, "l10": {}, "noise": {}}
for X in "rs":
    for T in ("fsm", "rep", "ind"):
        R["pairs"][f"{T}_{X}"] = {c: tphase(f"ADDM_{c}_{T}_{X}", T) for c in ("on", "offs", "win", "off")}
        for c in ("on", "offs", "win", "off"):
            if R["pairs"][f"{T}_{X}"][c]:
                R["pairs"][f"{T}_{X}"][c]["process"] = proc(f"ADDM_{c}_{T}_{X}")
        R["l10"][f"{T}_{X}"] = l10(f"ADDM_L10_{T}_{X}")
    files = [glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_ADDM_{c}_{X}.json") for c in ("noise_on", "noise_off")]
    files = [f[0] for f in files if f]
    if files:
        subprocess.run([sys.executable, "verify_meta.py", f"results/CHAIN/addm_meta_{X}.json"] + files, check=True)
        R["noise"][X] = json.load(open(f"results/CHAIN/addm_meta_{X}.json"))["summary"]

def tot(c, key):
    return sum(v[c][key] for v in R["pairs"].values() if v[c])

crit = {}
# 1. autonomous discovery in OFF-T fsm + breadth vs L10
want = {"SUF+STATE": ([("SUF", "id", 0)], "STATE"), "PRE+OUT+STATE": ([("OUT", "reverse"), ("PRE", "id", 0)], "STATE"),
        "IN+OUT+STATE": ([("IN", "reverse"), ("OUT", "reverse")], "STATE")}
found = {}
for X in "rs":
    p = R["pairs"][f"fsm_{X}"]["off"]
    strs = [(sorted(tuple(t) for t in s_[0]), s_[1]) for s_ in (p["strategies"] if p else [])]
    found[X] = {k: any(s_ == (sorted(v[0]), v[1]) for s_ in strs) for k, v in want.items()}
l10_tot = sum(v["solved"] for v in R["l10"].values() if v)
crit["1_autonomous"] = all(all(f.values()) for f in found.values())
crit["1_breadth"] = tot("on", "solved") >= 0.9 * l10_tot
crit["2_solved"] = tot("on", "solved") >= tot("offs", "solved")
crit["2_budget1s"] = tot("on", "le1s") >= 1.5 * tot("offs", "le1s")
pure = {X: sum(len(R["pairs"][f"{T}_{X}"]["on"]["pure_transfer"]) for T in ("fsm", "rep", "ind")) for X in "rs"}
crit["3_pure_transfer"] = all(v >= 1 for v in pure.values())
crit["3_vs_within"] = tot("on", "le1s") >= tot("win", "le1s")
crit["4_no_false_accept"] = sum(tot(c, "false_accept") for c in ("on", "offs", "win", "off")) == 0
imp_else = sum(len(v[c]["impossible"]) for v in R["pairs"].values() for c in v if v[c])
nocause = sum(len(v[c]["unknown_no_cause"]) for v in R["pairs"].values() for c in v if v[c])
crit["5_meta"] = (all(R["noise"].get(X, {}).get("certificates_checked", 0) >= 7 for X in "rs")
                  and all(R["noise"].get(X, {}).get("false_impossible", 1) == 0 for X in "rs") and imp_else == 0 and nocause == 0)
R["criteria"] = crit
R["detail"] = {"found_decompositions": found, "l10_solved": l10_tot,
               "on": {k: tot("on", k) for k in ("solved", "le1s", "task_cpu", "phase_cpu")},
               "offs": {k: tot("offs", k) for k in ("solved", "le1s", "task_cpu", "phase_cpu")},
               "win": {k: tot("win", k) for k in ("solved", "le1s", "task_cpu", "phase_cpu")},
               "off": {k: tot("off", k) for k in ("solved", "le1s", "task_cpu", "phase_cpu")},
               "pure_transfer": pure, "impossible_elsewhere": imp_else, "unknown_without_cause": nocause}
R["answer"] = "예" if all(crit.values()) else "아니오"
json.dump(R, open(sys.argv[1], "w"), indent=1)
print(json.dumps({"criteria": crit, "detail": R["detail"], "answer": R["answer"]}, indent=1))
