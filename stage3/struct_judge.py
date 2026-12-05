"""STRUCT verdict against STRUCT_PREREG.md. usage: python struct_judge.py out.json"""
import sys
import json
import glob

REPAIR_DEL = {"del_duplicate_string", "del_reverse_string", "del_binary_addition", "del_binary_multiplication",
              "del_parity_check", "del_even_pairs", "del_cycle_navigation"}


def load(tag):
    f = glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")
    if f:
        return json.load(open(f[0])), True
    p = glob.glob(f"results/CHAIN/partial_admit1_order11{tag}.json")
    return (json.load(open(p[0])), False) if p else (None, False)


def proc(tag):
    try:
        for line in open(f"results/CHAIN/LOG_{tag}.stdout.log"):
            if line.startswith("PEAK_RSS_MB"):
                v = line.split()
                return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}
    except FileNotFoundError:
        return None


def summary(tag):
    r, final = load(tag)
    if r is None:
        return None
    if not final:
        # solving finished, final judging died: accepted programs per phase (unjudged), phases from the twin run
        twin, _ = load(tag.replace("nostruct", "struct"))
        ph = {spec.split(":")[0]: {"solved": [n for n in names if n in r["solved"]], "false_accept": [], "task_cpu": None,
                                   "unsolved_cpu": None, "judged": False} for spec, names in twin["phases"]}
        return {"final": False, "phases": ph, "process": proc(tag), "structures": []}
    out = {"final": True, "process": proc(tag), "phases": {}, "structures": []}
    for spec, names in r["phases"]:
        dom = spec.split(":")[0]
        ph = {"solved": [], "false_accept": [], "task_cpu": round(sum(r["task_cpu"].get(n, 0) for n in names), 2),
              "unsolved_cpu": round(sum(r["task_cpu"].get(n, 0) for n in names if n not in r["solved"]), 2)}
        for n in names:
            if n in r["solved"]:
                (ph["solved"] if min(r["solved"][n]["judge"].values()) >= 0.99 else ph["false_accept"]).append(n)
        out["phases"][dom] = ph
    for n, st in r["disc_status"].items():
        sg = st.get("strategy") or {}
        if sg.get("inducer") == "STRUCT":
            prog = sg.get("program", "")
            parts = [p for p, key in (("pointer-arith", "'add'"), ("pointer-arith", "'sub'"), ("pointer-arith", "'dbl'"),
                                      ("pointer-arith", "'half'"), ("count", "'CNT'"), ("rank", "'INV'"),
                                      ("search", "'FIRST'"), ("branch", "'IF'")) if key in prog]
            ok = n in r["solved"] and min(r["solved"][n]["judge"].values()) >= 0.99
            out["structures"].append({"task": n, "found_by": sg.get("found_by"), "program": prog,
                                      "parts": sorted(set(parts)), "ood_ok": ok, "struct_cpu": st.get("struct_cpu")})
    return out


R = {t: summary(f"ST_{t}") for t in ("struct_x", "struct_y", "nostruct_x", "nostruct_y", "nomem_x", "fromstart_x")}
crit = {}
extra = {X: sorted(set(R[f"struct_{X}"]["phases"]["del"]["solved"]) - REPAIR_DEL) for X in "xy"}
crit["1_external_3_more"] = all(len(v) >= 3 for v in extra.values())
rasp_new = {X: sorted(set(R[f"struct_{X}"]["phases"]["rasp"]["solved"]) - set(R[f"nostruct_{X}"]["phases"]["rasp"]["solved"]))
            for X in "xy"}
crit["2_unseen_external_2"] = all(len(v) >= 2 for v in rasp_new.values())
crit["3_nostruct_none"] = all(not (set(R[f"nostruct_{X}"]["phases"]["del"]["solved"]) & set(extra[X])) for X in "xy")
fa = sum(len(ph["false_accept"]) for v in R.values() if v and v.get("final") for ph in v["phases"].values())
fa_list = sorted({(t, n) for t, v in R.items() if v and v.get("final") for ph in v["phases"].values() for n in ph["false_accept"]})
crit["4_no_false_accept"] = fa == 0
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오", "deletang_extra": extra,
       "rasp_struct_only": rasp_new, "false_accepts": fa, "false_accept_list": fa_list, "runs": R}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({k: out[k] for k in ("criteria", "answer", "deletang_extra", "rasp_struct_only", "false_accepts", "false_accept_list")}, indent=1))
for t, v in R.items():
    if v and v.get("final") is not None:
        print(t, "" if v.get("final") else "(unjudged: final judging died)", {d: (len(ph["solved"]), ph["task_cpu"], ph["unsolved_cpu"]) for d, ph in v["phases"].items()}, v["process"])
        print("   rasp solved:", v["phases"]["rasp"]["solved"])
    else:
        print(t, v)
