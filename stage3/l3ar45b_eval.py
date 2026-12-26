"""AR45b evaluation (DS45b / AS45b replace DS45 / AS45; other AR45 runs reused) (contract results/L3/L3_AR45_CONTRACT.md). Reads runs only."""
import json, collections, hashlib
import l3ar4_ss as SS, loop3, l3ar25_domain as D
S7 = SS.S7
A = "results/L3/ar45"
OLD = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "S3N"]
REG = OLD + ["S4", "S5", "S6B", "S7", "S8B"]
NEW = ["S9", "S10B"]
ALL = REG + NEW
ARMS45 = ["N45", "D45", "DS45b", "AS45b"]
FUT = ("F", "FE", "FL", "FEL", "FLL", "FC")


def path(s, arm):
    if arm in ("DS45b", "AS45b"):
        return f"{A}/runs_b"
    if s in NEW or arm in ARMS45:
        return f"{A}/runs"
    if s in ("S7", "S8B"):
        return "results/L3/ar44/runs"
    if arm == "C29R":
        return {"S4": "results/L3/ar41/runs", "S5": "results/L3/ar42/runs_new", "S6B": "results/L3/ar42/runs_new"}.get(s, "results/L3/ar40/runs")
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
            c["V"] += e["verdict"] == "VERIFIED"; c["W"] += e["verdict"] == "WRONG"; c["n"] += 1
            c["cpu"] += e["worker_task_cpu"] or 0; c["q"] += e["queries"]
            c["target_q"] += len(e.get("target_queries") or [])
            c["exact_cut"] += bool((e.get("evidence") or {}).get("exact_cut"))
            for k, v in (e.get("lib_view") or {}).items():
                c["view_" + k] += v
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
                src = by.get(r["resolves"].split(".")[0]); rec = {"set": s, "target_task": src, "winners": r["winners"], "resolves": r["resolves"]}
                if src and r.get("hypothesis_specs"):
                    st = tasks[src]; loop3.set_dom(st.domain)
                    hid = st._hidden([tup(x) for x, _ in st._fit()])[:400]
                    ag = [round(sum(_safe(S7.predictor(sp), x) == st.function(x) for x in hid) / max(1, len(hid)), 3) for sp in r["hypothesis_specs"]]
                    rec["agreement"] = dict(zip(r["hypotheses"], ag))
                    wa = [a for h, a in zip(r["hypotheses"], ag) if h in r["winners"]]
                    rec["winner_not_worse"] = (bool(wa) and max(wa) >= max(ag)) or (not wa and max(ag) < 1.0)
                    rec["winner_specs"] = sorted(json.dumps(sp, sort_keys=True) for h, sp in zip(r["hypotheses"], r["hypothesis_specs"]) if h in r["winners"])
                resol[key] = rec
    c["unjustified_promotions"] = len(unjust); c["resolutions"] = len(resol)
    c["resolutions_winner_worse"] = sum(1 for r in resol.values() if r.get("winner_not_worse") is False)
    return {"agg": {k: round(v, 2) if isinstance(v, float) else v for k, v in c.items()}, "resolutions": list(resol.values())}


def diff(sets, a, b):
    L, NW, G = [], [], []
    for s in sets:
        x, y = rows(s, a), rows(s, b)
        for n in x:
            if x[n]["verdict"] == "VERIFIED" and y[n]["verdict"] != "VERIFIED": L.append([s, n, y[n]["verdict"]])
            if y[n]["verdict"] == "WRONG" and x[n]["verdict"] != "WRONG": NW.append([s, n, x[n]["verdict"]])
            if y[n]["verdict"] == "VERIFIED" and x[n]["verdict"] != "VERIFIED": G.append([s, n, x[n]["verdict"]])
    return {"loss": L, "new_wrong": NW, "gain": G}


out = {}
for grp, sets in (("REG", REG), ("NEW", NEW)):
    for arm in ["C29R", "C43QL"] + ARMS45:
        out.setdefault(grp, {})[arm] = agg(sets, arm)
out["vs_C29R"] = {grp: {arm: diff(sets, "C29R", arm) for arm in ["C43QL"] + ARMS45} for grp, sets in (("REG", REG), ("NEW", NEW))}
ok = lambda arm: all(not out["vs_C29R"][g][arm]["loss"] and not out["vs_C29R"][g][arm]["new_wrong"] for g in ("REG", "NEW"))
know = lambda arm: all(out[g][arm]["agg"]["unjustified_promotions"] == 0 and out[g][arm]["agg"]["resolutions_winner_worse"] == 0 for g in ("REG", "NEW"))
nloss = lambda arm: sum(len(out["vs_C29R"][g][arm]["loss"]) + len(out["vs_C29R"][g][arm]["new_wrong"]) for g in ("REG", "NEW"))
cpu = lambda arm: round(out["REG"][arm]["agg"]["cpu"] + out["NEW"][arm]["agg"]["cpu"], 1)
out["P0_1"] = {"N45_loss0_newwrong0": ok("N45")}
out["P0_1_yes"] = ok("N45")
out["P0_2"] = {arm: {"loss0_newwrong0": ok(arm), "knowledge_ok": know(arm), "loss_plus_newwrong": nloss(arm), "cpu": cpu(arm),
                     "queries": out["REG"][arm]["agg"]["q"] + out["NEW"][arm]["agg"]["q"],
                     "target_q": out["REG"][arm]["agg"]["target_q"] + out["NEW"][arm]["agg"]["target_q"],
                     "resolutions": out["REG"][arm]["agg"]["resolutions"] + out["NEW"][arm]["agg"]["resolutions"]} for arm in ARMS45}
out["P0_2_yes"] = ok("AS45b") and know("AS45b") and nloss("AS45b") <= min(nloss("N45"), nloss("DS45b"))
# P1-a sharing: DS45 vs D45
rD = {(r["set"], r["resolves"]): r for g in ("REG", "NEW") for r in out[g]["D45"]["resolutions"]}
rS = {(r["set"], r["resolves"]): r for g in ("REG", "NEW") for r in out[g]["DS45b"]["resolutions"]}
contra = [k for k in rD if k in rS and rD[k].get("winner_specs") != rS[k].get("winner_specs")]
newres = [k for k in rS if k not in rD]
out["P1a"] = {"contradictions": contra, "new_resolutions": len(newres),
              "new_resolutions_winner_worse": sum(1 for k in newres if rS[k].get("winner_not_worse") is False),
              "DS45_loss0_newwrong0": ok("DS45b"), "target_q_D45": out["P0_2"]["D45"]["target_q"], "target_q_DS45": out["P0_2"]["DS45b"]["target_q"]}
out["P1a_yes"] = (not contra and out["P1a"]["new_resolutions_winner_worse"] == 0 and ok("DS45b")
                  and out["P1a"]["target_q_DS45"] < out["P1a"]["target_q_D45"])
# P1-b future value on the independent sets' future-use tasks (generation >= 4)
fut = {}
for arm in ("N45", "DS45b", "AS45b", "C29R"):
    for s in NEW:
        for n, e in rows(s, arm).items():
            t = n.split("-")[1].rstrip("0123456789")
            if t in FUT and e["generation"] >= 4:
                fut.setdefault(n, {})[arm] = [e["verdict"], e["queries"]]
pos = {arm: [n for n in fut if fut[n][arm][0] == "VERIFIED" and fut[n]["N45"][0] != "VERIFIED"] for arm in ("DS45b", "AS45b")}
neg = {arm: [n for n in fut if fut[n]["N45"][0] == "VERIFIED" and fut[n][arm][0] != "VERIFIED"] for arm in ("DS45b", "AS45b")}
wrong_fix = {arm: [n for n in fut if fut[n]["N45"][0] == "WRONG" and fut[n][arm][0] != "WRONG"] for arm in ("DS45b", "AS45b")}
out["P1b"] = {"future_tasks": len(fut), "pos": pos, "neg": neg, "wrong_avoided": wrong_fix,
              "queries": {arm: sum(fut[n][arm][1] for n in fut) for arm in ("N45", "DS45b", "AS45b", "C29R")}, "table": fut}
out["P1b_yes"] = any(pos[a] and not neg[a] for a in ("DS45b", "AS45b"))
sel = json.load(open(f"{A}/select/S10B_selected.json"))
out["S10B_selection"] = {"generated": sel["generated"], "selected": len(sel["selected"]), "by_type": sel["by_type_generated_selected"]}
json.dump(out, open(f"{A}/summary_b.json", "w"), indent=1, default=str)
for k in ("P0_1", "P0_1_yes", "P0_2", "P0_2_yes", "P1a", "P1a_yes", "P1b_yes", "S10B_selection"):
    print(k, json.dumps(out[k], default=str)[:1500])
print("P1b", {k: v for k, v in out["P1b"].items() if k != "table"})
for g in ("REG", "NEW"):
    for arm in out[g]:
        print(g, arm, out[g][arm]["agg"])
    print(g, {a: {k: len(v) for k, v in out["vs_C29R"][g][a].items()} for a in out["vs_C29R"][g]})
