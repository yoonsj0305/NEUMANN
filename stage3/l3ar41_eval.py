"""AR41 evaluation (contract results/L3/L3_AR41_CONTRACT.md). Reads runs only; no engine call."""
import json, collections, random
import l3s5_axiom as X, l3s7_axiom as S7, loop3
import l3ar_families as FAM, l3ar4_lineages as L4, l3ar41_lineages as L41
import l3ar25_domain as D

R41 = "results/L3/ar41"
ARMS = ["C29R", "C39", "C40c", "C40cM0"]
safe = lambda p, x: (lambda: p(x))() if True else None


def _safe(p, x):
    try:
        return p(x)
    except Exception:
        return None


def rows(path):
    return {e["name"]: e for e in json.load(open(path))}


def uses_lib(spec):
    return '"lib:' in json.dumps(spec or {}) or '"rev:' in json.dumps(spec or {})


# ---------- part 1: S4 situations ----------
fam = json.load(open(f"{R41}/families_S4.json"))
loop3.set_dom("nat")
hidden = FAM.inputs("nat", "hidden", random.Random(L41.SEED + "-hidden"))
situ = {}
for Ln in fam["lineages"]:                         # data-level presence of each situation (independent of any engine)
    F = L41.functions(Ln); G = Ln["gens"]; T1 = X._lit(Ln["T1"]); fT = L4.fn(T1)
    chk = {}
    if Ln["type"] in ("A", "R", "D"):
        H1 = X._lit(Ln["H1"]); fH = L4.fn(H1); tg = "3" if Ln["type"] != "D" else "4"
        pts = G[tg]["fit"]; ys = [F[tg](x) for x in pts]
        chk["trigger_contradicts_H1"] = sum(fH(x) != fT(x) for x in pts)
        chk["trigger_L2_explains"] = L4.l2_classes(pts, ys) != []
    if Ln["type"] == "XT":
        H1 = X._lit(Ln["H1"])
        chk["g2_points_refute_T1_built"] = sum(L41.L11.lc_fn(X._lit(G["2"]["t"]), {"P": fT})(x) != F["2"](x) for x in G["2"]["fit"])
    if Ln["type"] == "E":
        G2 = L4.fn(X._lit(Ln["G2"]))
        chk["G2_agrees_on_g1_points"] = all(G2(x) == fT(x) for x in G["1"]["fit"])
        chk["G2_differs_within_g1_scale"] = sum(G2(x) != fT(x) for x in range(0, 21))
    situ[Ln["name"]] = dict(chk, type=Ln["type"], gens=sorted(G, key=int))

out = {"situations_present": situ, "S4": {}}
for arm in ARMS:
    rw = rows(f"{R41}/runs/S4_{arm}.json")
    per = {}
    for Ln in fam["lineages"]:
        n = Ln["name"]; gs = sorted(Ln["gens"], key=int); last = gs[-1]
        rr = {g: rw[f"{n}-g{g}"] for g in gs}
        rec = {"verdicts": {g: rr[g]["verdict"] for g in gs},
               "revisions": {g: (rr[g]["revision"] or {}).get("via") or "revise" for g in gs if rr[g].get("revision")},
               "final_verified": rr[last]["verdict"] == "VERIFIED"}
        tg = {"A": "3", "R": "3", "D": "4", "E": "3"}.get(Ln["type"])
        if tg:
            rec["trigger_solved_without_memory"] = rr[tg]["verdict"] == "VERIFIED" and not uses_lib(rr[tg]["spec"])
        if Ln["type"] == "E":
            rec["false_revision"] = bool(rec["revisions"])
        per[n] = rec
    agg = collections.Counter()
    for n, rec in per.items():
        t = n.split("-")[1].rstrip("0123456789")
        agg[f"{t}_final_V"] += rec["final_verified"]; agg[f"{t}_n"] += 1
        agg[f"{t}_revised"] += bool(rec["revisions"]); agg[f"{t}_path_free"] += bool(rec.get("trigger_solved_without_memory"))
        agg["false_revision"] += bool(rec.get("false_revision"))
    for e in rw.values():
        agg["V"] += e["verdict"] == "VERIFIED"; agg["W"] += e["verdict"] == "WRONG"
        agg["cpu"] += e["worker_task_cpu"] or 0; agg["q"] += e["queries"]
        m = e.get("maintenance") or {}
        agg["maint_cpu"] += m.get("cpu", 0) or 0; agg["maint_rev"] += bool(m.get("revises"))
        for x in e.get("ingest") or []:
            agg["ingest_" + x[0]] += 1
    out["S4"][arm] = {"lineages": per, "agg": {k: round(v, 2) if isinstance(v, float) else v for k, v in agg.items()}}

base = rows(f"{R41}/runs/S4_C29R.json"); cand = rows(f"{R41}/runs/S4_C40c.json")
out["C40c_vs_C29R_S4"] = {
    "loss": [n for n in base if base[n]["verdict"] == "VERIFIED" and cand[n]["verdict"] != "VERIFIED"],
    "new_wrong": [n for n in base if cand[n]["verdict"] == "WRONG" and base[n]["verdict"] != "WRONG"],
    "gain": [n for n in base if cand[n]["verdict"] == "VERIFIED" and base[n]["verdict"] != "VERIFIED"],
    "situation_fail_where_C29R_passes": [n for n in out["S4"]["C29R"]["lineages"]
                                         if out["S4"]["C29R"]["lineages"][n]["final_verified"] and not out["S4"]["C40c"]["lineages"][n]["final_verified"]]}
m0 = rows(f"{R41}/runs/S4_C40cM0.json")
out["C40c_vs_C40cM0_S4"] = {"differ": {n: [m0[n]["verdict"], cand[n]["verdict"]] for n in cand if m0[n]["verdict"] != cand[n]["verdict"]}}
c = out["C40c_vs_C29R_S4"]
out["answer_yes"] = not c["loss"] and not c["new_wrong"] and not c["situation_fail_where_C29R_passes"] and out["S4"]["C40c"]["agg"]["false_revision"] == 0

# ---------- part 2: audit of the AR40c maintenance revisions (old sets + S3N) ----------
SETS = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "S3N"]
audit = []
for s in SETS:
    rc = rows(f"results/L3/ar40/runs_c/{s}_C40c.json")
    m0 = rows(f"{R41}/runs_m0/{s}_C40cM0.json")
    r29 = rows(f"results/L3/ar40/runs/{s}_C29R.json")
    if not any((e.get("revision") or {}).get("via") == "maintenance" for e in rc.values()):
        continue
    tasks = {t.name: t for t in D.tasks_of(s)}
    for n, e in rc.items():
        if (e.get("revision") or {}).get("via") != "maintenance":
            continue
        t = tasks[n]; dom = t.domain; loop3.set_dom(dom)
        alt = e["spec"]["concept"]; pa = S7.predictor(alt)
        g1 = [k for k in rc if k.rsplit("-g", 1)[0] == n.rsplit("-g", 1)[0] and rc[k]["generation"] == 1]
        mem = rc[g1[0]]["spec"] if g1 else None
        obs = [tuple(p) if not isinstance(p[0], list) else p for p in t._fit()] + [tuple(p) for p in e["trace"]]
        pm = S7.predictor(mem) if mem else None
        dis = [x for x, _ in obs if pm and _safe(pm, x) != _safe(pa, x)]
        lab_ok = all(_safe(S7.predictor(e["spec"]), x) == y for x, y in obs)
        tru = (t.meta or {}).get("T1")
        hid = t._hidden([x for x, _ in obs])[:400]
        alt_true = None
        if tru:
            ft = S7.predictor({"form": "L2", "t": tru})
            alt_true = sum(_safe(ft, x) == _safe(pa, x) for x in hid) / max(1, len(hid))
        mem_true = None
        if tru and pm:
            mem_true = sum(_safe(ft, x) == _safe(pm, x) for x in hid) / max(1, len(hid))
        audit.append({"set": s, "task": n, "C29R_revised_here": bool(r29[n].get("revision")),
                      "observed_points": len(obs), "observed_memory_vs_alt_disagree": len(dis), "task_law_fits_all_observed": lab_ok,
                      "memory_g1_spec": (mem or {}).get("t"), "alternative": alt.get("t"), "true_T1": tru,
                      "alt_agrees_true_T1_hidden": alt_true, "memory_agrees_true_T1_hidden": mem_true,
                      "verdict_C40c": e["verdict"], "verdict_without_maintenance": m0[n]["verdict"]})
out["audit"] = audit
old = collections.Counter(); diff = []
for s in SETS:
    rc = rows(f"results/L3/ar40/runs_c/{s}_C40c.json"); m0 = rows(f"{R41}/runs_m0/{s}_C40cM0.json")
    for n in rc:
        old["V_C40c"] += rc[n]["verdict"] == "VERIFIED"; old["W_C40c"] += rc[n]["verdict"] == "WRONG"
        old["V_M0"] += m0[n]["verdict"] == "VERIFIED"; old["W_M0"] += m0[n]["verdict"] == "WRONG"
        old["cpu_C40c"] += rc[n]["worker_task_cpu"] or 0; old["cpu_M0"] += m0[n]["worker_task_cpu"] or 0
        if rc[n]["verdict"] != m0[n]["verdict"]:
            diff.append([s, n, m0[n]["verdict"], rc[n]["verdict"]])
out["ablation_old"] = {"agg": {k: round(v, 2) if isinstance(v, float) else v for k, v in old.items()}, "differ_M0_to_C40c": diff}
json.dump(out, open(f"{R41}/summary.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in out.items() if k not in ("situations_present",)}, default=str)[:6000])
