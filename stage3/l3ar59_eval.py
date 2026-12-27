"""AR59a/AR59b evaluation (contracts L3_AR59A_CONTRACT.md, L3_AR59B_CONTRACT.md). Reads runs only."""
import json, os
A, LA = "results/L3/ar59/runs", "results/L3/ar59/lruns"
out = {"a": {}, "b": {}}

def stat(s, a):
    p = f"{A}/{s}_{a}.json"
    if not os.path.exists(p):
        return None
    d = json.load(open(p)); R = d["rows"]
    V = lambda r: r["verdict"] == "VERIFIED" or r.get("retro", {}).get("verdict") == "VERIFIED" or r.get("final", {}).get("verdict") == "VERIFIED"
    Wr = lambda r: r["verdict"] == "WRONG" or r.get("retro", {}).get("verdict") == "WRONG" or r.get("final", {}).get("verdict") == "WRONG"
    cpu = sum(r["cpu"] + r["acq_cpu"] for r in R) + d.get("final_cpu", 0)
    return {"solved": sum(V(r) and not Wr(r) for r in R), "wrong": sum(Wr(r) for r in R), "online": sum(r["verdict"] == "VERIFIED" for r in R),
            "cpu": round(cpu, 1), "acq_cpu": round(sum(r["acq_cpu"] for r in R), 1), "final_cpu": d.get("final_cpu", 0),
            "solved_ids": sorted(r["id"] for r in R if V(r) and not Wr(r)), "acq": d.get("acquisitions", []), "rows": R}

T = {(s, a): stat(s, a) for s in ("REL59", "HID59", "UNREL59") for a in ("NORETAIN", "RETAIN", "POOL", "SOLO_EQ", "SOLO_PER", "GATED")}
T = {k: v for k, v in T.items() if v}
out["a"]["table"] = {f"{s}/{a}": {k: v[k] for k in ("solved", "wrong", "online", "cpu", "acq_cpu", "final_cpu")} for (s, a), v in T.items()}
g = lambda s, a, k: T[(s, a)][k] if (s, a) in T else None
acqs = [(s, x) for s in ("REL59", "HID59") if (s, "POOL") in T for x in T[(s, "POOL")]["acq"] if x["found"]]
online_fail = lambda s, ids: all(r["verdict"] == "UNSOLVED" for r in T[(s, "POOL")]["rows"] if r["id"] in ids)
good = [(s, x["cid"], x["evidence"]) for s, x in acqs if online_fail(s, x["evidence"]) and sum(v == "VERIFIED" for v in x["retro"].values()) >= 2]
out["a"]["acquired"] = [(s, x["cid"], x["struct"], x["retro"]) for s, x in acqs]
out["a"]["A1"] = {"qualifying": good, "ok": len(good) >= 3}
try:
    sp = sum(g(s, "POOL", "solved") for s in ("REL59", "HID59")); sr = sum(g(s, "RETAIN", "solved") for s in ("REL59", "HID59"))
    se = sum(g(s, "SOLO_EQ", "solved") for s in ("REL59", "HID59"))
    cp = sum(g(s, "POOL", "cpu") for s in ("REL59", "HID59")); ce = sum(g(s, "SOLO_EQ", "cpu") for s in ("REL59", "HID59"))
    out["a"]["A2"] = {"POOL": sp, "RETAIN": sr, "ok": sp >= sr + 5}
    out["a"]["A3"] = {"POOL": sp, "SOLO_EQ": se, "cpu_POOL": cp, "cpu_SOLO_EQ": ce, "cpu_matched": ce >= 0.95 * cp, "ok": sp >= se + 3 and ce >= 0.95 * cp}
    out["a"]["A4"] = {"POOL": g("UNREL59", "POOL", "solved"), "RETAIN": g("UNREL59", "RETAIN", "solved"), "wrong": [g("UNREL59", "POOL", "wrong"), g("UNREL59", "RETAIN", "wrong")],
                      "ok": g("UNREL59", "POOL", "solved") - g("UNREL59", "RETAIN", "solved") <= 1 and g("UNREL59", "POOL", "wrong") <= g("UNREL59", "RETAIN", "wrong")}
    out["a"]["A5"] = {s: [g(s, "POOL", "wrong"), g(s, "RETAIN", "wrong")] for s in ("REL59", "HID59", "UNREL59")}
    out["a"]["A5_ok"] = all(p <= r + 1 for p, r in out["a"]["A5"].values())
    out["a"]["answer_yes"] = all([out["a"]["A1"]["ok"], out["a"]["A2"]["ok"], out["a"]["A3"]["ok"], out["a"]["A4"]["ok"], out["a"]["A5_ok"]])
    out["a"]["separation"] = {s: {"within(NORETAIN)": g(s, "NORETAIN", "solved"), "retention(RETAIN-NORETAIN)": g(s, "RETAIN", "solved") - g(s, "NORETAIN", "solved"),
                                  "pooling(POOL-RETAIN)": g(s, "POOL", "solved") - g(s, "RETAIN", "solved")} for s in ("REL59", "HID59", "UNREL59")}
    info = []
    for s, x in acqs:
        if (s, "SOLO_PER") in T:
            sol = set(T[(s, "SOLO_PER")]["solved_ids"])
            if not any(e in sol for e in x["evidence"]):
                info.append((s, x["cid"], x["evidence"], x["len"]))
    out["a"]["info_union_cases"] = info
    R, Gt = {r["id"]: r for r in T[("REL59", "RETAIN")]["rows"]}, {r["id"]: r for r in T[("REL59", "GATED")]["rows"]}
    both = [k for k in R if R[k]["verdict"] == "VERIFIED" and Gt[k]["verdict"] == "VERIFIED"]
    cr, cg = sum(R[k]["cpu"] for k in both), sum(Gt[k]["cpu"] for k in both)
    out["a"]["GATED"] = {"solved": [g("REL59", "GATED", "solved"), g("REL59", "RETAIN", "solved")], "wrong": [g("REL59", "GATED", "wrong"), g("REL59", "RETAIN", "wrong")],
                         "cosolved_cpu": [round(cg, 1), round(cr, 1)], "n_both": len(both),
                         "adoptable": g("REL59", "GATED", "solved") >= g("REL59", "RETAIN", "solved") - 1 and g("REL59", "GATED", "wrong") <= g("REL59", "RETAIN", "wrong") and cg <= 0.5 * cr}
except (TypeError, KeyError) as e:
    out["a"]["incomplete"] = repr(e)

L = {}
for a in ("FIX", "STD", "RES", "RES_RETAIN"):
    p = f"{LA}/eval_{a}.json"
    if os.path.exists(p):
        R = json.load(open(p))["rows"]
        kinds = {}
        for r in R:
            if r["verdict"] == "VERIFIED":
                kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
        L[a] = {"solved": sum(r["verdict"] == "VERIFIED" for r in R), "wrong": sum(r["verdict"] == "WRONG" for r in R),
                "cpu": round(sum(r["cpu"] for r in R), 1), "kinds": kinds, "lib_used": sum(1 for r in R if r["verdict"] == "VERIFIED" and "'Lc" in (r["struct"] or ""))}
out["b"]["table"] = L
if all(a in L for a in ("STD", "RES", "RES_RETAIN")):
    out["b"]["B1"] = L["RES"]["solved"] >= L["STD"]["solved"] + 5
    out["b"]["B2"] = L["RES"]["wrong"] <= L["STD"]["wrong"] + 2
    out["b"]["B3"] = L["RES_RETAIN"]["solved"] >= L["RES"]["solved"] + 3 and L["RES_RETAIN"]["wrong"] <= L["RES"]["wrong"] + 2
    out["b"]["answer_yes"] = out["b"]["B1"] and out["b"]["B2"] and out["b"]["B3"]
for part in ("a", "b"):
    for k, v in out[part].items():
        print(part, k, json.dumps(v)[:1500])
json.dump(out, open("results/L3/ar59/summary.json", "w"), indent=1)
