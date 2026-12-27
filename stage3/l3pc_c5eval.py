"""C-5 evaluation (contract results/L3/PHASEC_CONTRACT.md, C-5 section). Reads runs only; verdicts from the separate judge."""
import ast, json, os
import l3pc_judge as J
R = "results/L3/phaseC/runs"
M = [("REL", "ML"), ("REL", "STD"), ("REL", "NOLAYER"), ("REV", "ML"), ("UNREL", "ML")]
K = json.load(open("results/L3/phaseB/ar58/calibration.json"))["k_cpu_per_application"]
CAP_APPS = 20.0 / K


def ops(t):
    return 0 if isinstance(t, str) else 1 + sum(ops(c) for c in t[1:])


def ss(s):
    if s is None:
        return None
    if s.startswith("T["):
        inner = s[2:-1]
        if ", z=" in inner:
            term, _ = inner.rsplit(", z=", 1)
            return ops(ast.literal_eval(term)) + 1
        return ops(ast.literal_eval(inner))
    q, rest = s[2:-1].split(" + ", 1)
    return 1 + (1 if q.startswith("z=") else 0) + ss(rest)


def layers(s):
    return 0 if s is None or s.startswith("T[") else 1 + layers(s[2:-1].split(" + ", 1)[1])


def load(name):
    d = json.load(open(f"{R}/{name}.json")); v = J.verdicts(d)
    return d, v, {t["id"]: t for t in d["tasks"]}


out = {"per_run": {}}
both_apps = [0, 0]; all_apps = [0, 0]; cpu = {"wu": [0, 0], "cpu": [0, 0]}
fail = {k: [] for k in ("lost", "new_wrong", "size_increase", "unsound_structure_change", "violations", "unknown")}
for s, a in M:
    key = f"{s}_{a}"
    r = {}
    for mode in ("wu", "cpu"):
        d4, v4, t4 = load(f"C4_{key}_{mode}"); d5, v5, t5 = load(f"C5_{key}_{mode}")
        lost = [i for i in v4 if v4[i] == "VERIFIED" and v5[i] != "VERIFIED"]
        nw = [i for i in v5 if v5[i] == "WRONG" and v4[i] != "WRONG"]
        both = [i for i in v4 if v4[i] == "VERIFIED" and v5[i] == "VERIFIED"]
        inc = [i for i in both if ss(t5[i]["struct"]) > ss(t4[i]["struct"])]
        dec = [i for i in both if ss(t5[i]["struct"]) < ss(t4[i]["struct"])]
        diff = [i for i in t4 if t4[i]["struct"] != t5[i]["struct"]]
        rr = {"lost": lost, "new_wrong": nw, "size_increase": inc, "size_decrease": dec, "struct_diff": diff,
              "solved": [sum(x == "VERIFIED" for x in v4.values()), sum(x == "VERIFIED" for x in v5.values())],
              "wrong": [sum(x == "WRONG" for x in v4.values()), sum(x == "WRONG" for x in v5.values())],
              "unknown": [sum(x == "UNKNOWN" for x in v4.values()), sum(x == "UNKNOWN" for x in v5.values())],
              "process_cpu": [d4["totals"]["process_cpu"], d5["totals"]["process_cpu"]],
              "maxrss_mb": [d4["totals"]["maxrss_mb"], d5["totals"]["maxrss_mb"]],
              "verification_queries": [d4["totals"].get("verification_queries"), d5["totals"].get("verification_queries")],
              "observation_reads": [d4["totals"].get("observation_reads"), d5["totals"].get("observation_reads")],
              "bnb": d5["totals"].get("bnb", {}),
              "knowledge": {"laws": [sum(1 for t in t4.values() if t["struct"]), sum(1 for t in t5.values() if t["struct"])],
                            "formed": [sum(layers(t["struct"]) for t in t4.values()), sum(layers(t["struct"]) for t in t5.values())],
                            "law_struct_diff": diff}}
        if mode == "wu":
            ba = [sum(t4[i]["apps"] for i in both), sum(t5[i]["apps"] for i in both)]
            aa = [sum(t["apps"] for t in t4.values()), sum(t["apps"] for t in t5.values())]
            rr["apps_both_verified"] = ba + [round(ba[1] / ba[0], 4) if ba[0] else None]
            rr["apps_all_tasks"] = aa + [round(aa[1] / aa[0], 4)]
            both_apps[0] += ba[0]; both_apps[1] += ba[1]; all_apps[0] += aa[0]; all_apps[1] += aa[1]
            rr["unsound_structure_change"] = [i for i in diff if t4[i]["apps"] < 0.98 * CAP_APPS]
            rr["per_tag_apps"] = {k: [d4["totals"]["per_tag"].get(k, [0, 0])[1], d5["totals"]["per_tag"].get(k, [0, 0])[1]] for k in set(d4["totals"]["per_tag"]) | set(d5["totals"]["per_tag"])}
            fail["unsound_structure_change"] += [f"{key}:{i}" for i in rr["unsound_structure_change"]]
        fail["lost"] += [f"{key}/{mode}:{i}" for i in lost]; fail["new_wrong"] += [f"{key}/{mode}:{i}" for i in nw]
        fail["size_increase"] += [f"{key}/{mode}:{i}" for i in inc]
        fail["violations"] += [f"{key}/{mode}"] * rr["bnb"].get("violations", 0)
        fail["unknown"] += [f"{key}/{mode}:{i}" for i, x in v5.items() if x == "UNKNOWN"]
        cpu[mode][0] += rr["process_cpu"][0]; cpu[mode][1] += rr["process_cpu"][1]
        r[mode] = rr
    # CPU mode vs frozen originals
    fr = {x["id"]: x["verdict"] for x in json.load(open(f"results/L3/ar58/runs/{s}_{a}.json"))["rows"]}
    _, v5c, _ = load(f"C5_{key}_cpu")
    r["cpu_vs_frozen"] = {"lost": [i for i in fr if fr[i] == "VERIFIED" and v5c[i] != "VERIFIED"],
                          "new_wrong": [i for i in v5c if v5c[i] == "WRONG" and fr[i] != "WRONG"],
                          "gained": [i for i in v5c if v5c[i] == "VERIFIED" and fr[i] != "VERIFIED"]}
    fail["lost"] += [f"{key}/frozen:{i}" for i in r["cpu_vs_frozen"]["lost"]]; fail["new_wrong"] += [f"{key}/frozen:{i}" for i in r["cpu_vs_frozen"]["new_wrong"]]
    out["per_run"][key] = r
out["apps_both_verified_M"] = both_apps + [round(both_apps[1] / both_apps[0], 4)]
out["apps_all_tasks_M"] = all_apps + [round(all_apps[1] / all_apps[0], 4)]
out["process_cpu_M"] = {m: v + [round(v[1] / v[0], 4)] for m, v in cpu.items()}
out["criteria"] = {"1_apps<=0.70": out["apps_both_verified_M"][2] <= 0.70, "2_lost0": not fail["lost"], "3_new_wrong0": not fail["new_wrong"],
                   "4_size_increase0": not fail["size_increase"], "6_unknown": fail["unknown"], "7_violations0": not fail["violations"],
                   "7_sound_structure_changes": not fail["unsound_structure_change"]}
out["failures"] = fail
out["answer_yes"] = all(v for k, v in out["criteria"].items() if k != "6_unknown")
json.dump(out, open("results/L3/phaseC/c5_eval.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("apps_both_verified_M", "apps_all_tasks_M", "process_cpu_M", "criteria", "failures", "answer_yes")}, indent=0))
for key, r in out["per_run"].items():
    print(key, "wu", {k: r["wu"][k] for k in ("apps_both_verified", "apps_all_tasks", "struct_diff", "size_decrease", "bnb", "per_tag_apps")}, "| cpu", r["cpu"]["solved"], r["cpu"]["wrong"], r["cpu_vs_frozen"])
