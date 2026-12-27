"""AR46 evaluation (contract results/L3/L3_AR46_CONTRACT.md). Reads runs only."""
import json, collections
A = "results/L3/ar46"
OLD = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "S3N"]
REG = OLD + ["S4", "S5", "S6B", "S7", "S8B", "S9", "S10B"]
NEW = ["S11", "S12B"]
FUT = ("F", "FE", "FL", "FEL", "FLL", "FC")


def path(s, arm):
    if arm in ("A46n", "A46", "N46") or s in NEW:
        return f"{A}/runs"
    if arm == "AS45c":
        return "results/L3/ar45/runs_c"
    if s in ("S9", "S10B"):
        return "results/L3/ar45/runs"
    if s in ("S7", "S8B"):
        return "results/L3/ar44/runs"
    return {"S4": "results/L3/ar41/runs", "S5": "results/L3/ar42/runs_new", "S6B": "results/L3/ar42/runs_new"}.get(s, "results/L3/ar40/runs")


def rows(s, arm):
    return {e["name"]: e for e in json.load(open(f"{path(s, arm)}/{s}_{arm}.json"))}


def agg(sets, arm):
    c = collections.Counter(); unjust = set()
    for s in sets:
        for n, e in rows(s, arm).items():
            v = e["verdict"]; c["n"] += 1; c[v] += 1
            c["cpu"] += e["worker_task_cpu"] or 0; c["q"] += e["queries"]; c["target_q"] += len(e.get("target_queries") or [])
            c["abstain"] += (e.get("evidence") or {}).get("state") == "ABSTAIN"
            for k, x in (e.get("lib_view") or {}).items():
                if isinstance(x, (int, float)):
                    c["view_" + k] += x
            for x in e.get("ingest") or []:
                if x[0] == "superseded" and "resolved" not in x:
                    unjust.add((s, x[1], x[2]))
    c["unjustified_promotions"] = len(unjust)
    ans = c["VERIFIED"] + c["WRONG"]
    c["answered_accuracy"] = c["VERIFIED"] / ans if ans else 0
    c["solve_rate"] = c["VERIFIED"] / c["n"] if c["n"] else 0
    c["abstain_rate"] = c["abstain"] / c["n"] if c["n"] else 0
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in c.items()}


def diff(sets, a, b):
    L, NW, G = [], [], []
    for s in sets:
        x, y = rows(s, a), rows(s, b)
        for n in x:
            if x[n]["verdict"] == "VERIFIED" and y[n]["verdict"] != "VERIFIED": L.append([s, n, y[n]["verdict"]])
            if y[n]["verdict"] == "WRONG" and x[n]["verdict"] != "WRONG": NW.append([s, n, x[n]["verdict"]])
            if y[n]["verdict"] == "VERIFIED" and x[n]["verdict"] != "VERIFIED": G.append([s, n, x[n]["verdict"]])
    return {"loss": L, "new_wrong": NW, "gain": G}


out = {"REG": {a: agg(REG, a) for a in ("C29R", "AS45c", "A46n", "A46", "N46")},
       "NEW": {a: agg(NEW, a) for a in ("C29R", "A46n", "A46", "N46")}}
out["vs_C29R"] = {"REG": {a: diff(REG, "C29R", a) for a in ("AS45c", "A46n", "A46", "N46")},
                  "NEW": {a: diff(NEW, "C29R", a) for a in ("A46n", "A46", "N46")}}
out["A46n_vs_AS45c_REG"] = diff(REG, "AS45c", "A46n")
d = out["vs_C29R"]
out["P0a"] = {g: {"loss": len(d[g]["A46n"]["loss"]), "new_wrong": len(d[g]["A46n"]["new_wrong"])} for g in ("REG", "NEW")}
out["P0a_yes"] = all(v["loss"] == 0 and v["new_wrong"] == 0 for v in out["P0a"].values())
cA, cB = out["REG"]["A46n"]["cpu"], out["REG"]["AS45c"]["cpu"]
lnA = len(d["REG"]["A46n"]["loss"]) + len(d["REG"]["A46n"]["new_wrong"]); lnB = len(d["REG"]["AS45c"]["loss"]) + len(d["REG"]["AS45c"]["new_wrong"])
out["P0b"] = {"cpu_A46n": cA, "cpu_AS45c": cB, "ratio": round(cA / cB, 4), "cpu_C29R": out["REG"]["C29R"]["cpu"],
              "loss_newwrong_A46n": lnA, "loss_newwrong_AS45c": lnB}
out["P0b_yes"] = cA <= 0.85 * cB and lnA <= lnB
n_a, n_n = out["NEW"]["A46"], out["NEW"]["A46n"]
out["P1a"] = {"A46": {k: n_a[k] for k in ("VERIFIED", "WRONG", "solve_rate", "answered_accuracy", "abstain_rate", "unjustified_promotions")},
              "A46n": {k: n_n[k] for k in ("VERIFIED", "WRONG", "solve_rate", "answered_accuracy", "abstain_rate", "unjustified_promotions")},
              "C29R": {k: out["NEW"]["C29R"][k] for k in ("VERIFIED", "WRONG", "solve_rate", "answered_accuracy")}}
out["P1a_yes"] = n_a["answered_accuracy"] > n_n["answered_accuracy"] and n_a["WRONG"] < n_n["WRONG"] and n_a["unjustified_promotions"] == 0
fut = {}
for arm in ("N46", "A46n", "A46", "C29R"):
    for s in NEW:
        for n, e in rows(s, arm).items():
            t = n.split("-")[1].rstrip("0123456789")
            if t in FUT and e["generation"] >= 4:
                fut.setdefault(n, {})[arm] = e["verdict"]
pos = [n for n in fut if fut[n]["A46n"] == "VERIFIED" and fut[n]["N46"] != "VERIFIED"]
neg = [n for n in fut if fut[n]["N46"] == "VERIFIED" and fut[n]["A46n"] != "VERIFIED"]
out["P1b"] = {"future_tasks": len(fut), "pos": pos, "neg": neg, "table": fut}
out["P1b_yes"] = bool(pos) and not neg
sel = json.load(open(f"{A}/select/S12B_selected.json"))
out["S12B_selection"] = {"generated": sel["generated"], "selected": len(sel["selected"]), "by_type": sel["by_type_generated_selected"]}
json.dump(out, open(f"{A}/summary.json", "w"), indent=1, default=str)
for k in ("P0a", "P0a_yes", "P0b", "P0b_yes", "P1a", "P1a_yes", "P1b_yes", "S12B_selection"):
    print(k, json.dumps(out[k], default=str)[:1200])
print("P1b", out["P1b"]["pos"], out["P1b"]["neg"], out["P1b"]["future_tasks"])
for g in ("REG", "NEW"):
    for a in out[g]:
        print(g, a, out[g][a])
    print(g, {a: {k: len(v) for k, v in out["vs_C29R"][g][a].items()} for a in out["vs_C29R"][g]})
