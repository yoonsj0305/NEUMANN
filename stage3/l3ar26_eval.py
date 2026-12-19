"""AR26 evaluation (contract results/L3/L3_AR26_CONTRACT.md)."""
import json, os, collections
import l3ar25_domain as D, l3ar_harness as H, loop3, l3s7_axiom as S7
R21, R23, R24D, R25, R = "results/L3/ar21/runs", "results/L3/ar23/runs", "results/L3/ar24/runs", "results/L3/ar25/runs", "results/L3/ar26/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
tup = lambda v: tuple(tup(a) for a in v) if isinstance(v, list) else v


def load(d, s, a):
    p = f"{d}/{s}_{a}.json"
    return {(e["name"], e["generation"]): e for e in json.load(open(p))} if os.path.exists(p) else None


def size(d, x):
    return x[0] if d == "rel" else (len(x) if d == "list" else x)


def wrong_range(runs, arm, sets):
    """per WRONG answer: the first failing hidden input inside / outside the sizes this task actually observed"""
    c = collections.Counter(); ex = []
    for s in sets:
        rows = load(runs, s, arm)
        if rows is None:
            continue
        T = {(t.name, t.generation): t for t in D.tasks_of(s)}
        for k, e in rows.items():
            if e["verdict"] != "WRONG":
                continue
            t = T[k]; loop3.set_dom(t.domain)
            fit = t._fit(); tr = [(tup(x), tup(y)) for x, y in e["trace"]]
            seen = {x for x, _ in fit} | {x for x, _ in tr}
            obs_sizes = {size(t.domain, x) for x in seen if x is not None}
            p = S7.predictor(S7._norm(e["spec"]))
            fx = None
            for x in t._hidden(seen):
                try:
                    if p(x) != t.function(x):
                        fx = x; break
                except Exception:
                    fx = x; break
            where = "inside" if fx is not None and size(t.domain, fx) in obs_sizes else ("outside" if fx is not None else "none")
            c[where] += 1
            ex.append([s, k[0], (e["spec"] or {}).get("form"), where])
    return dict(c), ex


out = {}
# P0-1: path independence on L26 + probe
for s in ("L26", "probe"):
    rows = {a: load(R, s, a) for a in ("C26L", "C26F", "C26F0", "C26A")}
    tab = []
    for k in sorted(rows["C26L"], key=lambda k: (k[1], k[0])):
        tab.append([k[0], k[1]] + [(rows[a][k]["verdict"], (rows[a][k]["spec"] or {}).get("form")) for a in ("C26L", "C26F", "C26F0", "C26A")])
    out[f"P01_{s}"] = tab
    lin = lambda name: name.rsplit("-g", 1)[0] if s == "L26" else name[-1]          # probe: g1a/g2a/g3a -> lineage 'a'
    for a in ("C26F", "C26F0", "C26A"):
        fact_lin = {lin(k[0]) for k, e in rows[a].items() if k[1] == 1 and (e["spec"] or {}).get("form") == "FACT"}
        loss = [k[0] for k, e in rows[a].items() if k[1] >= 2 and lin(k[0]) in fact_lin
                and rows["C26L"][k]["verdict"] == "VERIFIED" and e["verdict"] != "VERIFIED"]
        gain = [k[0] for k, e in rows[a].items() if k[1] >= 2 and lin(k[0]) in fact_lin
                and rows["C26L"][k]["verdict"] != "VERIFIED" and e["verdict"] == "VERIFIED"]
        out[f"P01_{s}_{a}"] = {"gen1_FACT_lineages": sorted(fact_lin), "loss_vs_C26L": loss, "gain_vs_C26L": gain}
    out[f"P01_{s}_verdicts"] = {a: dict(collections.Counter(e["verdict"] for e in rows[a].values())) for a in rows}
# P0-2: preservation
for arm in ("C26L", "C26F", "C26A"):
    loss, gain, neww = [], [], []
    for s in SETS:
        a, b = load(R21, s, "C16"), load(R, s, arm)
        if b is None:
            continue
        for k in a:
            va, vb = a[k]["verdict"], b[k]["verdict"]
            if va == "VERIFIED" and vb != "VERIFIED": loss.append([s, k[0], va, vb])
            if va != "VERIFIED" and vb == "VERIFIED": gain.append([s, k[0], va, vb])
            if vb == "WRONG" and va != "WRONG": neww.append([s, k[0], va, vb])
    rows12 = [e for s in SETS for e in (load(R, s, arm) or {}).values()]
    x = [e for s in ("X21", "X22") for e in (load(R, s, arm) or {}).values()]
    r24 = load(R, "R24", arm) or {}
    out[f"P02_{arm}"] = {"loss": loss, "gain": gain, "new_wrong": neww,
                         "12": dict(collections.Counter(e["verdict"] for e in rows12)), "cpu12": round(sum(e["worker_task_cpu"] or 0 for e in rows12), 1),
                         "X": dict(collections.Counter(e["verdict"] for e in x)), "cpuX": round(sum(e["worker_task_cpu"] or 0 for e in x), 1),
                         "R24": {t: dict(collections.Counter(e["verdict"] for e in r24.values() if e["meta"]["kind"] == t)) for t in "ABC"},
                         "cpuR24": round(sum(e["worker_task_cpu"] or 0 for e in r24.values()), 1),
                         "FACT_adopted": sum(1 for s in SETS + ["X21", "X22", "R24", "L26"] for e in (load(R, s, arm) or {}).values() if (e["spec"] or {}).get("form") == "FACT"),
                         "C1_over_construct": sum(1 for s in SETS + ["X21", "X22", "R24", "L26"] for e in (load(R, s, arm) or {}).values()
                                                  if (e["spec"] or {}).get("form") == "C1" and (e["spec"].get("concept") or {}).get("form") in ("FACT", "STRUCT")),
                         "search_skipped": sum(1 for s in SETS + ["X21", "X22", "R24"] for e in (load(R, s, arm) or {}).values() if e.get("search_skipped"))}
ALL = SETS + ["X21", "X22", "R24"]
for arm, d in (("C25", R25), ("C26L", R), ("C26F", R), ("C26A", R)):
    out[f"range_{arm}"], _ = wrong_range(d, arm, ALL)
json.dump(out, open("results/L3/ar26/summary.json", "w"), indent=1, default=str)
for k, v in out.items():
    if not k.startswith("P01_") or "_C26" in k or "verdicts" in k:
        print(k, v)
