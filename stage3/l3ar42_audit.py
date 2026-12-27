"""AR42 step 0 (no engine run): re-audit of the AR40 revisions with the claim target taken from the library key
(key = hash of the source task's name, l3ar_harness tid), not from the lineage; and the identifiability probe
(how many L2 <= 4 classes, consistent with the source task's evidence, reproduce the new task's labels through the
adopted relation). Usage: python3 l3ar42_audit.py <out.json> <set>=<runs.json> ..."""
import json, sys, hashlib, time
import l3ar4_ss as SS, loop3, l3ar25_domain as D
S7, X = SS.S7, SS.X


def tid(name):
    return "t" + str(int(hashlib.sha256(f"AR1|{name}".encode()).hexdigest(), 16) % 10 ** 12)


def tup(x):
    return tuple(tup(v) for v in x) if isinstance(x, list) else x


def obs_of(task, row):
    o = [(tup(x), tup(y)) for x, y in task._fit()] + [(tup(p[0]), tup(p[1])) for p in (row.get("trace") or [])]
    return list(dict(o).items())


def classes(xs, ok):
    n = 0; seen = []
    for s, sz, v in X.enum_terms([("x", tuple(xs))], lambda s, i: X.ev_x(s, xs[i]), 4):
        if any(z is None for z in v):
            continue
        if ok(v):
            n += 1; seen.append(X._r(s))
    return n, seen[:4]


def audit(setname, path):
    tasks = {t.name: t for t in D.tasks_of(setname)}
    by_tid = {tid(n): n for n in tasks}
    rows = {e["name"]: e for e in json.load(open(path))}
    out = []
    for n, e in rows.items():
        rv = e.get("revision")
        if not rv or not e.get("spec") or e["spec"].get("form") != "C1":
            continue
        key = str(rv.get("revises", "")).split(":")[-1].replace(".rev", "")
        src = by_tid.get(key)
        t = tasks[n]; loop3.set_dom(t.domain)
        alt = e["spec"]["concept"]; pa = S7.predictor(alt); rel = X._lit(e["spec"]["t"])
        ob = obs_of(t, e); rec = {"set": setname, "task": n, "via": rv.get("via") or "revise", "kind": rv.get("kind"),
                                  "revises": key, "source_task": src, "relation": e["spec"]["t"], "alternative": alt.get("t")}
        if src:
            st = tasks[src]; ES = obs_of(st, rows.get(src, {}))
            hid = st._hidden([x for x, _ in ES])[:400]
            ft = st.function
            mem = (rows.get(src) or {}).get("spec")
            rec["alt_agrees_source_truth_hidden"] = round(sum(SS._safe(pa, x) == ft(x) for x in hid) / max(1, len(hid)), 3)
            if mem:
                pm = S7.predictor(mem)
                rec["memory_spec"] = mem.get("t")
                rec["memory_agrees_source_truth_hidden"] = round(sum(SS._safe(pm, x) == ft(x) for x in hid) / max(1, len(hid)), 3)
            xs = [x for x, _ in ob] + [x for x, _ in ES if x not in dict(ob)]
            ys = [y for _, y in ob]; ey = dict(ES); no = len(ob)
            t0 = time.process_time()
            k, ex = classes(xs, lambda v: all(X.ev_xr(rel, xs[i], v[i]) == ys[i] for i in range(no))
                            and all(v[no + j] == ey[xs[no + j]] for j in range(len(xs) - no)))
            k2, _ = classes(xs[:no], lambda v: all(X.ev_xr(rel, xs[i], v[i]) == ys[i] for i in range(no)))
            rec.update(identifying_classes=k, identifying_examples=ex, classes_task_only=k2, probe_cpu=round(time.process_time() - t0, 2))
        rec["verdict"] = e["verdict"]
        out.append(rec)
    return out


if __name__ == "__main__":
    res = []
    for a in sys.argv[2:]:
        s, p = a.split("=")
        r = audit(s, p); res += r
        for x in r:
            print({k: x.get(k) for k in ("set", "task", "via", "kind", "source_task", "alt_agrees_source_truth_hidden",
                                         "memory_agrees_source_truth_hidden", "identifying_classes", "classes_task_only")}, flush=True)
    json.dump(res, open(sys.argv[1], "w"), indent=1, default=str)
