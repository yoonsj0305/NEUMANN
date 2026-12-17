"""AR43b evaluation (adds C43QL = C43Q + lc_fair; other runs of AR43 reused) (contract results/L3/L3_AR43_CONTRACT.md). P0: C43 / C43Q (knowledge semantics); P1: C43L (LC gate).
Reads runs only."""
import json, collections, hashlib
import l3ar4_ss as SS, loop3, l3ar25_domain as D
S7 = SS.S7
A = "results/L3/ar43"
OLD = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "S3N"]
GROUPS = {"old": OLD, "S4": ["S4"], "S5": ["S5"], "S6B": ["S6B"]}
PRIOR = {("old", "C29R"): "results/L3/ar40/runs", ("S4", "C29R"): "results/L3/ar41/runs",
         ("S5", "C29R"): "results/L3/ar42/runs_new", ("S6B", "C29R"): "results/L3/ar42/runs_new",
         ("old", "C42b"): "results/L3/ar42/runs_old_b", ("S4", "C42b"): "results/L3/ar42/runs_new_b",
         ("S5", "C42b"): "results/L3/ar42/runs_new_b", ("S6B", "C42b"): "results/L3/ar42/runs_new_b"}
ARMS = ["C29R", "C42b", "C43", "C43Q", "C43L", "C43QL"]
AR38G = [("E2", "D2-2-wrong-g2"), ("R1", "R1-7-correct-g3"), ("S3", "S3-3-g3")]


def rows(g, s, arm):
    p = PRIOR.get((g, arm), f"{A}/runs")
    return {e["name"]: e for e in json.load(open(f"{p}/{s}_{arm}.json"))}


def tid(n):
    return "t" + str(int(hashlib.sha256(f"AR1|{n}".encode()).hexdigest(), 16) % 10 ** 12)


def tup(x):
    return tuple(tup(v) for v in x) if isinstance(x, list) else x


def _safe(p, x):
    try:
        return p(x)
    except Exception:
        return None


out = {}
for g, sets in GROUPS.items():
    for arm in ARMS:
        c = collections.Counter(); unjust, resol = set(), {}
        for s in sets:
            rw = rows(g, s, arm)
            tasks = None
            for n, e in rw.items():
                c["V"] += e["verdict"] == "VERIFIED"; c["W"] += e["verdict"] == "WRONG"
                c["cpu"] += e["worker_task_cpu"] or 0; c["q"] += e["queries"]
                c["target_q"] += len(e.get("target_queries") or [])
                lcn = (e.get("evidence") or {}).get("lc_classes") or 0; c["lc_classes"] += lcn
                for x in e.get("ingest") or []:
                    if x[0] == "superseded" and "resolved" not in x:
                        unjust.add((s, x[1], x[2]))
                    c["ingest_" + x[0]] += 1
                for r in e.get("target_resolutions") or []:
                    key = (s, r["resolves"], tuple(r["winners"]))
                    if key in resol:
                        continue
                    if tasks is None:
                        tasks = {t.name: t for t in D.tasks_of(s)}; by = {tid(k): k for k in tasks}
                    src = by.get(r["resolves"].split(".")[0]); rec = {"target_task": src, "winners": r["winners"], "query": r["query"]}
                    if src and r.get("hypothesis_specs"):
                        st = tasks[src]; loop3.set_dom(st.domain)
                        hid = st._hidden([tup(x) for x, _ in st._fit()])[:400]
                        ag = [round(sum(_safe(S7.predictor(sp), x) == st.function(x) for x in hid) / max(1, len(hid)), 3)
                              for sp in r["hypothesis_specs"]]
                        rec["agreement"] = dict(zip(r["hypotheses"], ag))
                        wa = [a for h, a in zip(r["hypotheses"], ag) if h in r["winners"]]
                        rec["winner_not_worse"] = bool(wa) and max(wa) >= max(ag) or (not wa and max(ag) < 1.0)
                    resol[key] = rec
        c["unjustified_promotions"] = len(unjust)
        c["resolutions"] = len(resol)
        c["resolutions_winner_worse"] = sum(1 for r in resol.values() if r.get("winner_not_worse") is False)
        out.setdefault(g, {})[arm] = {"agg": {k: round(v, 2) if isinstance(v, float) else v for k, v in c.items()},
                                     "unjustified_promotions": sorted(map(list, unjust)), "resolutions": list(resol.values())}
cmp = {}
for g, sets in GROUPS.items():
    for arm in ARMS[1:]:
        L, NW, G = [], [], []
        for s in sets:
            a, b = rows(g, s, "C29R"), rows(g, s, arm)
            for n in a:
                if a[n]["verdict"] == "VERIFIED" and b[n]["verdict"] != "VERIFIED": L.append([s, n, b[n]["verdict"]])
                if b[n]["verdict"] == "WRONG" and a[n]["verdict"] != "WRONG": NW.append([s, n, a[n]["verdict"]])
                if b[n]["verdict"] == "VERIFIED" and a[n]["verdict"] != "VERIFIED": G.append([s, n, a[n]["verdict"]])
        cmp.setdefault(g, {})[arm] = {"loss": L, "new_wrong": NW, "gain": G}
out["vs_C29R"] = cmp
bid = {arm: {f"{s}/{n}": rows("old", s, arm)[n]["verdict"] for s, n in AR38G} for arm in ARMS[1:]}
out["bidir"] = bid
tot = lambda arm: sum(out[g][arm]["agg"]["cpu"] for g in GROUPS)
out["cpu_total"] = {arm: round(tot(arm), 1) for arm in ARMS}
nl = lambda arm: all(not cmp[g][arm]["loss"] and not cmp[g][arm]["new_wrong"] for g in GROUPS)
out["P0_C43Q"] = {"loss0_newwrong0": nl("C43Q"),
                  "unjustified_promotions0": all(out[g]["C43Q"]["agg"]["unjustified_promotions"] == 0 for g in GROUPS),
                  "winner_never_worse": all(out[g]["C43Q"]["agg"]["resolutions_winner_worse"] == 0 for g in GROUPS),
                  "bidir_kept": all(v == "VERIFIED" for v in bid["C43Q"].values())}
out["P0_yes"] = all(out["P0_C43Q"].values())
out["P0_C43_report"] = {"loss0_newwrong0": nl("C43"),
                        "unjustified_promotions0": all(out[g]["C43"]["agg"]["unjustified_promotions"] == 0 for g in GROUPS)}
xt2 = rows("S6B", "S6B", "C43L")["S6-XT2-g4"]["verdict"]
out["P1_C43L"] = {"XT2_g4_verified": xt2 == "VERIFIED", "loss0_newwrong0": nl("C43L"),
                  "cpu_within_1.10_of_C42b": tot("C43L") <= 1.10 * tot("C42b"), "bidir_kept": all(v == "VERIFIED" for v in bid["C43L"].values())}
out["P1_yes"] = all(out["P1_C43L"].values())
out["P01_C43QL"] = {"loss0_newwrong0": nl("C43QL"),
                    "unjustified_promotions0": all(out[g]["C43QL"]["agg"]["unjustified_promotions"] == 0 for g in GROUPS),
                    "winner_never_worse": all(out[g]["C43QL"]["agg"]["resolutions_winner_worse"] == 0 for g in GROUPS),
                    "bidir_kept": all(v == "VERIFIED" for v in bid["C43QL"].values()),
                    "cpu_within_1.10_of_C42b": tot("C43QL") <= 1.10 * tot("C42b")}
out["P01_yes"] = all(out["P01_C43QL"].values())
json.dump(out, open(f"{A}/summary_b.json", "w"), indent=1, default=str)
for k in ("P0_C43Q", "P0_yes", "P0_C43_report", "P1_C43L", "P1_yes", "P01_C43QL", "P01_yes", "cpu_total", "bidir"):
    print(k, out[k])
for g in GROUPS:
    for arm in ARMS:
        print(g, arm, out[g][arm]["agg"])
    print(g, {a: {k: v for k, v in cmp[g][a].items()} for a in cmp[g]})
