"""AR44 evaluation (contract results/L3/L3_AR44_CONTRACT.md). Reads runs only."""
import json, collections, hashlib
import l3ar4_ss as SS, loop3, l3ar25_domain as D
S7 = SS.S7
A = "results/L3/ar44"
OLD = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "S3N"]
NEW = ["S7", "S8B"]
REG = OLD + ["S4", "S5", "S6B"]


def path(s, arm):
    if s in NEW:
        return f"{A}/runs"
    if arm == "C44S":
        return f"{A}/runs_reg"
    return "results/L3/ar43/runs"


def rows(s, arm):
    return {e["name"]: e for e in json.load(open(f"{path(s, arm)}/{s}_{arm}.json"))}


def tid(n):
    return "t" + str(int(hashlib.sha256(f"AR1|{n}".encode()).hexdigest(), 16) % 10 ** 12)


def tup(x):
    return tuple(tup(v) for v in x) if isinstance(x, list) else x


def _safe(p, x):
    try:
        return p(x)
    except Exception:
        return None


def agg(sets, arm):
    c = collections.Counter(); unjust, resol = set(), {}
    for s in sets:
        rw = rows(s, arm); tasks = None
        for n, e in rw.items():
            c["V"] += e["verdict"] == "VERIFIED"; c["W"] += e["verdict"] == "WRONG"
            c["cpu"] += e["worker_task_cpu"] or 0; c["q"] += e["queries"]
            c["target_q"] += len(e.get("target_queries") or [])
            for x in e.get("ingest") or []:
                if x[0] == "superseded" and "resolved" not in x:
                    unjust.add((s, x[1], x[2]))
            for r in e.get("target_resolutions") or []:
                c["resolution_events"] += 1; c["resolution_reused"] += bool(r.get("reused"))
                key = (s, r["resolves"], tuple(r["winners"]))
                if key in resol:
                    continue
                if tasks is None:
                    tasks = {t.name: t for t in D.tasks_of(s)}; by = {tid(k): k for k in tasks}
                src = by.get(r["resolves"].split(".")[0]); rec = {"set": s, "target_task": src, "winners": r["winners"]}
                if src and r.get("hypothesis_specs"):
                    st = tasks[src]; loop3.set_dom(st.domain)
                    hid = st._hidden([tup(x) for x, _ in st._fit()])[:400]
                    ag = [round(sum(_safe(S7.predictor(sp), x) == st.function(x) for x in hid) / max(1, len(hid)), 3) for sp in r["hypothesis_specs"]]
                    rec["agreement"] = dict(zip(r["hypotheses"], ag))
                    wa = [a for h, a in zip(r["hypotheses"], ag) if h in r["winners"]]
                    rec["winner_not_worse"] = (bool(wa) and max(wa) >= max(ag)) or (not wa and max(ag) < 1.0)
                resol[key] = rec
    c["unjustified_promotions"] = len(unjust); c["resolutions"] = len(resol)
    c["resolutions_winner_worse"] = sum(1 for r in resol.values() if r.get("winner_not_worse") is False)
    return {"agg": {k: round(v, 2) if isinstance(v, float) else v for k, v in c.items()}, "resolutions": list(resol.values()),
            "unjustified": sorted(map(list, unjust))}


def diff(sets, a, b):
    L, NW, G = [], [], []
    for s in sets:
        x, y = rows(s, a), rows(s, b)
        for n in x:
            if x[n]["verdict"] == "VERIFIED" and y[n]["verdict"] != "VERIFIED": L.append([s, n, y[n]["verdict"]])
            if y[n]["verdict"] == "WRONG" and x[n]["verdict"] != "WRONG": NW.append([s, n, x[n]["verdict"]])
            if y[n]["verdict"] == "VERIFIED" and x[n]["verdict"] != "VERIFIED": G.append([s, n, x[n]["verdict"]])
    return {"loss": L, "new_wrong": NW, "gain": G}


out = {"new": {arm: agg(NEW, arm) for arm in ("C29R", "C43NL", "C43QL", "C44S")}}
out["new_vs_C29R"] = {arm: diff(NEW, "C29R", arm) for arm in ("C43NL", "C43QL", "C44S")}
q1 = out["new"]["C43QL"]["agg"]; d1 = out["new_vs_C29R"]["C43QL"]
out["Q1"] = {"loss0_newwrong0": not d1["loss"] and not d1["new_wrong"], "unjustified_promotions0": q1["unjustified_promotions"] == 0,
             "winner_never_worse": q1["resolutions_winner_worse"] == 0}
out["Q1_yes"] = all(out["Q1"].values())
d2 = diff(NEW, "C43NL", "C43QL")
fut = {}
for s in NEW:
    for arm in ("C29R", "C43NL", "C43QL", "C44S"):
        for n, e in rows(s, arm).items():
            t = n.split("-")[1].rstrip("0123456789")
            if t in ("F", "FE") and n.endswith("-g4"):
                f = fut.setdefault(n, {}); f[arm] = [e["verdict"], e["queries"], e["worker_task_cpu"]]
out["future_tasks_g4"] = fut
out["Q2"] = {"C43QL_only": d2["gain"], "C43NL_only": d2["loss"], "C43QL_new_wrong": d2["new_wrong"]}
out["Q2_yes"] = len(d2["gain"]) >= 1 and not d2["loss"] and not d2["new_wrong"]
reg = {arm: agg(REG, arm) for arm in ("C43QL", "C44S")}
out["reg"] = reg
vd = diff(REG + NEW, "C43QL", "C44S"); vd2 = diff(REG + NEW, "C44S", "C43QL")
tq = lambda arm: reg[arm]["agg"]["target_q"] + out["new"][arm]["agg"]["target_q"]
rs = lambda arm: sorted((r["set"], r["target_task"], tuple(r["winners"])) for r in reg[arm]["resolutions"] + out["new"][arm]["resolutions"])
out["Q3"] = {"target_q_C43QL": tq("C43QL"), "target_q_C44S": tq("C44S"), "verdict_changes": vd["loss"] + vd["gain"],
             "resolutions_equal": rs("C43QL") == rs("C44S"),
             "resolution_targets_C43QL": len(rs("C43QL")), "resolution_targets_C44S": len(rs("C44S"))}
out["Q3_yes"] = tq("C44S") < tq("C43QL") and not out["Q3"]["verdict_changes"] and out["Q3"]["resolutions_equal"]
sel = json.load(open(f"{A}/select/S8B_selected.json"))
out["S8B_selection"] = {"generated": sel["generated"], "selected": len(sel["selected"]), "by_type": sel["by_type_generated_selected"]}
json.dump(out, open(f"{A}/summary.json", "w"), indent=1, default=str)
for k in ("Q1", "Q1_yes", "Q2", "Q2_yes", "Q3", "Q3_yes", "S8B_selection", "new_vs_C29R"):
    print(k, json.dumps(out[k], default=str)[:1500])
for arm in out["new"]:
    print("new", arm, out["new"][arm]["agg"])
for arm in reg:
    print("reg", arm, reg[arm]["agg"])
print("future", json.dumps(fut)[:3000])
