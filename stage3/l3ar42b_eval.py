"""AR42b evaluation (C42b = C42 + structures kept on supersession; C29R/C40c/C42 runs of AR42 reused) (contract results/L3/L3_AR42_CONTRACT.md). Reads runs only."""
import json, collections, hashlib
import l3ar4_ss as SS, loop3, l3ar25_domain as D
S7 = SS.S7
A = "results/L3/ar42"
OLD = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "S3N"]
PATH = {("old", "C29R"): "results/L3/ar40/runs", ("old", "C40c"): "results/L3/ar40/runs_c",
        ("old", "C42"): f"{A}/runs_old", ("old", "C42M0"): f"{A}/runs_old",
        ("S4", "C29R"): "results/L3/ar41/runs", ("S4", "C40c"): "results/L3/ar41/runs",
        ("S4", "C42"): f"{A}/runs_new", ("S4", "C42M0"): f"{A}/runs_new",
        ("old", "C42b"): f"{A}/runs_old_b", ("old", "C42bM0"): f"{A}/runs_old_b"}
GROUPS = {"old": OLD, "S4": ["S4"], "S5": ["S5"], "S6B": ["S6B"]}
ARMS = ["C29R", "C40c", "C42", "C42M0", "C42b", "C42bM0"]
AR38G = [("E2", "D2-2-wrong-g2"), ("R1", "R1-7-correct-g3"), ("S3", "S3-3-g3")]


def path(group, arm):
    return PATH.get((group, arm), f"{A}/runs_new_b" if arm.startswith("C42b") else f"{A}/runs_new")


def rows(group, s, arm):
    return {e["name"]: e for e in json.load(open(f"{path(group, arm)}/{s}_{arm}.json"))}


def tid(n):
    return "t" + str(int(hashlib.sha256(f"AR1|{n}".encode()).hexdigest(), 16) % 10 ** 12)


def tup(x):
    return tuple(tup(v) for v in x) if isinstance(x, list) else x


def _safe(p, x):
    try:
        return p(x)
    except Exception:
        return None


def revisions(s, rw):
    """recorded claim revisions (held ones excluded), audited against the source task's true function"""
    tasks = {t.name: t for t in D.tasks_of(s)}; by = {tid(n): n for n in tasks}
    out = []
    for n, e in rw.items():
        rv = e.get("revision")
        if not rv or rv.get("held"):
            continue
        key = str(rv.get("revises", "")).split(":")[-1].replace(".rev", "")
        src = by.get(key); spec = e.get("spec") or {}
        rec = {"task": n, "via": rv.get("via") or "revise", "source": src}
        if src and spec.get("form") == "C1":
            st = tasks[src]; loop3.set_dom(st.domain)
            ex = [tup(x) for x, _ in st._fit()]
            hid = st._hidden(ex)[:400]; pa = S7.predictor(spec["concept"])
            rec["alt_agrees_truth"] = round(sum(_safe(pa, x) == st.function(x) for x in hid) / max(1, len(hid)), 3)
        else:
            rec["alt_agrees_truth"] = None
        out.append(rec)
    return out


out = {}
for g, sets in GROUPS.items():
    for arm in ARMS:
        c = collections.Counter(); revs, held, inval, cyc = [], [], set(), 0
        for s in sets:
            rw = rows(g, s, arm)
            for n, e in rw.items():
                c["V"] += e["verdict"] == "VERIFIED"; c["W"] += e["verdict"] == "WRONG"; c["n"] += 1
                c["cpu"] += e["worker_task_cpu"] or 0; c["q"] += e["queries"]
                m = e.get("maintenance") or {}; c["maint_cpu"] += m.get("cpu", 0) or 0
                cg = e.get("claim_gate")
                if cg and not cg.get("grounded"):
                    held.append([s, n, cg.get("identifying_classes"), cg.get("revises")])
                for x in e.get("ingest") or []:
                    if x[0] == "invalidated" and "old-reproduces-evidence" in x:
                        inval.add((s, x[1]))
                    if x[0] == "cycles":
                        cyc = max(cyc, x[1])
                    c["ingest_" + x[0]] += 1
            revs += [dict(r, set=s) for r in revisions(s, rw)]
        c["revisions"] = len(revs)
        c["false_revisions"] = sum(r["alt_agrees_truth"] is not None and r["alt_agrees_truth"] < 1.0 for r in revs)
        c["unaudited_revisions"] = sum(r["alt_agrees_truth"] is None for r in revs)
        out.setdefault(g, {})[arm] = {"agg": {k: round(v, 2) if isinstance(v, float) else v for k, v in c.items()},
                                     "revisions": revs, "held": held, "unjustified_invalidations": sorted(inval),
                                     "max_cycles": cyc}
cmp = {}
for g, sets in GROUPS.items():
    for arm in ("C40c", "C42", "C42M0", "C42b", "C42bM0"):
        L, NW, G = [], [], []
        for s in sets:
            a, b = rows(g, s, "C29R"), rows(g, s, arm)
            for n in a:
                if a[n]["verdict"] == "VERIFIED" and b[n]["verdict"] != "VERIFIED": L.append([s, n, b[n]["verdict"]])
                if b[n]["verdict"] == "WRONG" and a[n]["verdict"] != "WRONG": NW.append([s, n, a[n]["verdict"]])
                if b[n]["verdict"] == "VERIFIED" and a[n]["verdict"] != "VERIFIED": G.append([s, n, a[n]["verdict"]])
        cmp.setdefault(g, {})[arm] = {"loss": L, "new_wrong": NW, "gain": G}
out["vs_C29R"] = cmp
pos, neg = [], []
for g in ("S5", "S6B"):
    a, b = rows(g, g, "C42bM0"), rows(g, g, "C42b")
    for n in a:
        if b[n]["verdict"] == "VERIFIED" and a[n]["verdict"] != "VERIFIED": pos.append([g, n, a[n]["verdict"]])
        if a[n]["verdict"] == "VERIFIED" and b[n]["verdict"] != "VERIFIED": neg.append([g, n, b[n]["verdict"]])
out["causal_new"] = {"C42_only": pos, "C42M0_only": neg}
vm = {}
for s, n in AR38G:
    vm[f"{s}/{n}"] = rows("old", s, "C42b")[n]["verdict"]
out["bidir_gains_C42b"] = vm
C = "C42b"
crit = {
    "loss0_newwrong0": all(not cmp[g][C]["loss"] and not cmp[g][C]["new_wrong"] for g in GROUPS),
    "false_revisions0": all(out[g][C]["agg"]["false_revisions"] == 0 for g in GROUPS),
    "unjustified_invalidations0": all(not out[g][C]["unjustified_invalidations"] for g in GROUPS),
    "cycles0": all(out[g][C]["max_cycles"] == 0 for g in GROUPS),
    "bidir_kept": all(v == "VERIFIED" for v in vm.values()),
    "causal_new": len(pos) >= 1 and not neg}
out["criteria"] = crit; out["answer_yes"] = all(crit.values())
sel = json.load(open(f"{A}/select/S6B_selected.json"))
out["S6B_selection"] = {"generated": sel["generated"], "selected": len(sel["selected"]), "by_type": sel["by_type_generated_selected"]}
json.dump(out, open(f"{A}/summary_b.json", "w"), indent=1, default=str)
print(json.dumps({k: out[k] for k in ("criteria", "answer_yes", "causal_new", "bidir_gains_C42b", "S6B_selection")}, default=str))
for g in GROUPS:
    for arm in ARMS:
        print(g, arm, out[g][arm]["agg"], "held", len(out[g][arm]["held"]), "inval", len(out[g][arm]["unjustified_invalidations"]), "cyc", out[g][arm]["max_cycles"])
    print(g, {a: {k: len(v) for k, v in cmp[g][a].items()} for a in cmp[g]})
