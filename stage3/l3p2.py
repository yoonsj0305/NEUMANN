"""AR59a (contract results/L3/L3_AR59A_CONTRACT.md): concept acquisition from evidence pooled across tasks.
Same substrate and residual solver as AR58 (l3p1: reference, composition, well-founded self-reference; AR55 enumerator);
no new operation. Arms differ only in what is kept between tasks (the residual decomposition is identical):

  NORETAIN  every task solved alone (library always empty)
  RETAIN    AR58 ML library (task laws + formed auxiliaries); on failure, the task's unexplained tables
            U = {y, dy, d2y} are matched to library concepts under an index shift s in [-2, 2] (reference + composition)
  POOL      RETAIN + failure memory: unexplained tables of failed tasks are kept; when tables of >= 2 tasks coincide
            (shifted, >= 10 overlapping values, >= 4 distinct), their union is one candidate concept, searched once with
            budget k * CPU_ACQ and residual depth DACQ; if found it enters the library and the evidence tasks are re-solved
  SOLO_EQ   RETAIN + on failure, the task's own table searched with depth DACQ and budget B (B fixed so that the total
            extra CPU equals POOL's on the same stream; set in the contract procedure)
  SOLO_PER  RETAIN + on failure, own-table acquisition with 2 * CPU_ACQ (the budget POOL gives a pair; upper reference)
  GATED     RETAIN with the residual search tried only when the direct relation is missing or longer than G operations
After the stream, every retention arm re-solves its still-unsolved tasks once with its final library (final pass).
Usage: python3 l3p2.py build | run <stream> <arm> <outdir> [solo_budget]"""
import json, os, random, sys, time
import loop2, loop3
import l3p1 as P1
from l3p1 import Fn, direct, ssize, build_fn, uses, residual_layers, show, dl

CPU, CPU_ACQ, DMAX, DACQ, G, W = 20.0, 20.0, 2, 4, 3, 30
SHIFTS = (-2, -1, 0, 1, 2)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar59")


def solve(tab, lib, cids, depth, dmax, t_end, formed, gate=1):
    """AR58 ML solve with residual depth dmax and gate (residual tried unless a direct relation of size <= gate exists)"""
    s = direct(tab, lib, cids, time.process_time() + (t_end - time.process_time()) / 2 if depth < dmax else t_end)
    if depth >= dmax or (s is not None and ssize(s) <= gate):
        return s
    ns = sorted(tab)
    cands = [("r1", None, {n: tab[n] - tab[n - 1] for n in ns if n - 1 in tab})]
    for cid in cids:
        kv = {n: lib[cid](n) for n in ns}
        if all(v is not None for v in kv.values()):
            cands.append(("z", cid, {n: tab[n] - kv[n] for n in ns}))
    cands = [(q, c, r) for q, c, r in cands if len(r) >= 8 and min(r.values()) >= 0 and dl(r.values()) < dl([tab[n] for n in r])]
    cands.sort(key=lambda c: dl(c[2].values()))
    best, chosen = s, []
    for q, cid, r in cands:
        if time.process_time() > t_end:
            break
        sub_formed = []
        sub = solve(r, lib, cids, depth + 1, dmax, t_end, sub_formed, gate)
        if sub is not None:
            cand = ("R", q, cid, (r, sub))
            if best is None or ssize(cand) < ssize(best):
                best, chosen = cand, sub_formed + [(r, sub)]
    if best is not None and best[0] == "R":
        formed.extend(chosen)
    return best


# ---------------------------------------------------------------- unexplained tables and matching
def unexplained(tab):
    """the task's own table and its first and second difference tables (the residual chain), when non-negative"""
    out, t = [], dict(tab)
    for order in range(3):
        if len(t) >= 10 and min(t.values()) >= 0 and len(set(t.values())) >= 4:
            out.append((order, dict(t)))
        ns = sorted(t)
        t = {n: t[n] - t[n - 1] for n in ns if n - 1 in t}
    return out


def match_tables(u, v):
    """shift s with u[n] == v[n + s] on >= 10 overlapping indices (all equal), or None"""
    for s in SHIFTS:
        ov = [n for n in u if n + s in v]
        if len(ov) >= 10 and all(u[n] == v[n + s] for n in ov):
            return s
    return None


def match_fn(u, f):
    for s in SHIFTS:
        ok, cnt = True, 0
        for n in sorted(u):
            if n + s < f.lo:
                continue
            fv = f(n + s)
            if fv is None or fv != u[n]:
                ok = False; break
            cnt += 1
        if ok and cnt >= 10:
            return s
    return None


def shifted(lib, cid, s):
    key = f"{cid}@{s}"
    if key not in lib:
        f = lib[cid]
        lib[key] = (lambda f, s: lambda n: f(n + s))(f, s)
    return key


def path_struct(tab, order, zkey):
    """structure that reads y from its order-th difference table explained by concept zkey"""
    tabs = [dict(tab)]
    for _ in range(order):
        t = tabs[-1]; ns = sorted(t)
        tabs.append({n: t[n] - t[n - 1] for n in ns if n - 1 in t})
    st = ("T", "z", zkey)
    for k in range(order, 0, -1):
        st = ("R", "r1", None, (tabs[k], st))
    return st


def judge(tab, judged, st, lib):
    try:
        f = build_fn(tab, st, lib)
        return all(f(n) == y for n, y in judged.items())
    except Exception:
        return False


def explain_by_library(tab, lib, cids):
    """failure evidence matched to a kept concept under a shift: returns a structure or None"""
    for order, u in unexplained(tab):
        for cid in cids:
            s = match_fn(u, lib[cid])
            if s is not None:
                return path_struct(tab, order, shifted(lib, cid, s))
    return None


# ---------------------------------------------------------------- run
def run(stream, arm, outdir, solo_budget=None):
    data = json.load(open(os.path.join(OUT, "streams59.json")))
    tasks = data[stream]
    loop3.set_dom("nat")
    lib, meta, rows = {}, {}, []
    fails = []                 # failure memory: (task index, order, table)
    clusters = []              # {"ev": {task_i: (order, shift)}, "M": merged table, "spent": cpu, "k_tried": k, "cid": id}
    acq_log = []
    tabs = {}
    gate = G if arm == "GATED" else 1
    keep = arm != "NORETAIN"

    def add_law(i, oid, s, tab, formed):
        dep = 1 + max([meta[c]["depth"] for c in uses(s) if c in meta] or [0])
        cid = f"L{oid}"
        lib[cid] = build_fn(tab, s, lib)
        meta[cid] = {"kind": "law", "depth": dep, "used_by": set(), "last": i, "promoted": False}
        for k, (r, sub) in enumerate(formed):
            fid = f"F{oid}_{k}"
            lib[fid] = build_fn(r, sub, lib)
            meta[fid] = {"kind": "formed", "depth": dep, "used_by": set(), "last": i, "promoted": False}

    def note_use(i, oid, s):
        for c in uses(s):
            c0 = c.split("@")[0]
            if c0 in meta:
                meta[c0]["used_by"].add(oid); meta[c0]["last"] = i
                if len(meta[c0]["used_by"]) >= 2:
                    meta[c0]["promoted"] = True

    def active(i):
        return [c for c in meta if meta[c]["promoted"] or i - meta[c]["last"] <= W or meta[c]["kind"] == "acquired"]

    for i, o in enumerate(tasks):
        off, vals = o["offset"], o["terms"]
        tab = {off + j: vals[j] for j in range(16)}
        judged = {off + j: vals[j] for j in range(16, 30)}
        tabs[i] = (tab, judged)
        cids = active(i) if keep else []
        t0 = time.process_time()
        formed = []
        s = solve(tab, lib, cids, 0, DMAX, t0 + CPU, formed, gate)
        how = "solve"
        if s is None and keep:
            s = explain_by_library(tab, lib, cids)
            how = "library-shift" if s is not None else how
        cpu = time.process_time() - t0
        row = {"i": i, "id": o["id"], "role": o.get("role"), "cpu": round(cpu, 3), "acq_cpu": 0.0, "how": how}
        if s is not None:
            ok = judge(tab, judged, s, lib)
            row.update(verdict="VERIFIED" if ok else "WRONG", struct=show(s), used=sorted(uses(s)), layers=residual_layers(s))
            if keep:
                note_use(i, o["id"], s)
                add_law(i, o["id"], s, tab, formed)
        else:
            row.update(verdict="UNSOLVED", struct=None, used=[], layers=0)
            if arm == "POOL":
                ta = time.process_time()
                acquire_pool(i, tab, lib, meta, fails, clusters, tasks, tabs, rows, row, acq_log, add_law)
                row["acq_cpu"] = round(time.process_time() - ta, 3)
            elif arm in ("SOLO_EQ", "SOLO_PER"):
                ta = time.process_time()
                B = float(solo_budget) if arm == "SOLO_EQ" else 2 * CPU_ACQ
                f2 = []
                s2 = solve(tab, lib, active(i), 0, DACQ, ta + B, f2)
                if s2 is not None:
                    ok = judge(tab, judged, s2, lib)
                    row["retro"] = {"verdict": "VERIFIED" if ok else "WRONG", "struct": show(s2), "via": "own-acquisition"}
                    note_use(i, o["id"], s2); add_law(i, o["id"], s2, tab, f2)
                row["acq_cpu"] = round(time.process_time() - ta, 3)
        rows.append(row)
        print(stream, arm, i, o["id"], row["verdict"], row["cpu"], row["acq_cpu"], row["struct"], row.get("retro", {}).get("verdict", ""), flush=True)

    # final pass: still-unsolved tasks once more with the final library (retention arms)
    final_cpu = 0.0
    if keep:
        for row in rows:
            if row["verdict"] == "VERIFIED" or row.get("retro", {}).get("verdict") == "VERIFIED":
                continue
            if row["verdict"] == "WRONG" or row.get("retro", {}).get("verdict") == "WRONG":
                continue
            tab, judged = tabs[row["i"]]
            t0 = time.process_time()
            cids = active(len(tasks))
            s = solve(tab, lib, cids, 0, DMAX, t0 + CPU, [], gate)
            if s is None:
                s = explain_by_library(tab, lib, cids)
            dt = time.process_time() - t0; final_cpu += dt
            if s is not None:
                ok = judge(tab, judged, s, lib)
                row["final"] = {"verdict": "VERIFIED" if ok else "WRONG", "struct": show(s), "cpu": round(dt, 3)}
            print(stream, arm, "final", row["id"], row.get("final", {}).get("verdict", "UNSOLVED"), round(dt, 2), flush=True)
    os.makedirs(outdir, exist_ok=True)
    json.dump({"rows": rows, "acquisitions": acq_log, "final_cpu": round(final_cpu, 2),
               "clusters": [{"ev": {str(k): v for k, v in c["ev"].items()}, "len": len(c["M"]), "spent": round(c["spent"], 2), "cid": c.get("cid")} for c in clusters],
               "solo_budget": solo_budget}, open(os.path.join(outdir, f"{stream}_{arm}.json"), "w"), indent=1)


def acquire_pool(i, tab, lib, meta, fails, clusters, tasks, tabs, rows, row, acq_log, add_law):
    """record the failed task's unexplained tables; join or open clusters with coinciding tables of other failed tasks;
    acquire a concept from each cluster whose evidence count grew to >= 2"""
    mine = unexplained(tab)
    grown = []
    for order, u in mine:
        for c in clusters:
            if i in c["ev"]:
                continue
            s = match_tables(u, c["M"])
            if s is not None:
                ok = all(c["M"].get(n + s, u[n]) == u[n] for n in u)
                if ok:
                    for n in u:
                        c["M"][n + s] = u[n]
                    c["ev"][i] = (order, s)
                    if c not in grown:
                        grown.append(c)
        for (j, oj, v) in fails:
            if j == i or any(j in c["ev"] and i in c["ev"] for c in clusters):
                continue
            s = match_tables(u, v)
            if s is not None:
                # frame = v's indices: v[n] = M[n]; u[n] = v[n + s]
                M = dict(v)
                for n in u:
                    M[n + s] = u[n]
                c = {"ev": {j: (oj, 0), i: (order, s)}, "M": M, "spent": 0.0, "k_tried": 0}
                clusters.append(c); grown.append(c)
    for order, u in mine:
        fails.append((i, order, u))
    for c in grown:
        k = len(c["ev"])
        if c.get("cid") or k < 2 or k <= c["k_tried"]:
            continue
        c["k_tried"] = k
        budget = k * CPU_ACQ - c["spent"]
        t0 = time.process_time()
        f2 = []
        cids = [x for x in meta if meta[x]["promoted"] or i - meta[x]["last"] <= W or meta[x]["kind"] == "acquired"]
        s = solve(c["M"], lib, cids, 0, DACQ, t0 + max(0.0, budget), f2)
        c["spent"] += time.process_time() - t0
        ent = {"at": i, "k": k, "len": len(c["M"]), "spent": round(c["spent"], 2), "found": s is not None,
               "evidence": [tasks[j]["id"] for j in c["ev"]]}
        if s is not None:
            cid = f"C{len([a for a in acq_log if a['found']])}"
            lib[cid] = build_fn(c["M"], s, lib)
            meta[cid] = {"kind": "acquired", "depth": 1, "used_by": set(), "last": i, "promoted": True}
            c["cid"] = cid
            ent["cid"], ent["struct"] = cid, show(s)
            ent["retro"] = {}
            for j, (oj, sj) in c["ev"].items():
                tj, jj = tabs[j]
                st = path_struct(tj, oj, shifted(lib, cid, sj))
                ok = judge(tj, jj, st, lib)
                v = "VERIFIED" if ok else "WRONG"
                ent["retro"][tasks[j]["id"]] = v
                target = row if j == i else rows[j]
                if target["verdict"] == "UNSOLVED" and "retro" not in target:
                    target["retro"] = {"verdict": v, "struct": show(st), "via": cid}
                    meta[cid]["used_by"].add(tasks[j]["id"])
        acq_log.append(ent)


# ---------------------------------------------------------------- build (evaluator side; relations never reach the engine)
def build():
    import pickle, collections
    D, pairs = pickle.load(open("/tmp/rel59b.pkl", "rb"))
    adj = collections.defaultdict(set)
    byb = collections.defaultdict(set)
    for a, b, order, sh in pairs:
        adj[a].add(b); adj[b].add(a); byb[b].add(a)
    comps, seen = [], set()
    for x in sorted(adj):
        if x in seen:
            continue
        comp, st = set(), [x]
        while st:
            y = st.pop()
            if y in comp:
                continue
            comp.add(y); st.extend(adj[y])
        seen |= comp; comps.append(sorted(comp))
    T = lambda aid, role: {"id": aid, "role": role, "offset": D[aid]["off"], "terms": D[aid]["vals"][:30], "name": D[aid]["N"][:100]}
    r = random.Random("AR59-STREAMS")
    hid_c = [c for c in comps if any(len(byb[b]) >= 2 for b in c if b in byb)]
    rel_c = [c for c in comps if c not in hid_c]
    r.shuffle(hid_c); r.shuffle(rel_c)
    hid, hidden = [], []
    for c in hid_c:
        hb = [b for b in c if len(byb.get(b, ())) >= 2]
        items = [T(a, "dependent") for a in c if a not in hb]
        if len(hid) + len(items) > 80:
            continue
        hid += items; hidden += hb
    rel = []
    for c in rel_c:
        items = [T(a, "base" if a in byb else "dependent") for a in c]
        if len(rel) + len(items) > 80:
            continue
        rel += items
    r.shuffle(hid); r.shuffle(rel)
    linked = set(adj)
    pool = sorted(a for a in D if D[a]["blk"] in ("A010", "A011", "A012", "A013", "A014") and a not in linked)
    unrel = [T(a, "unrelated") for a in r.sample(pool, 80)]
    rels = [(a, b, o, s) for a, b, o, s in pairs if a in {t["id"] for t in rel + hid} or b in {t["id"] for t in rel + hid}]
    json.dump({"REL59": rel, "HID59": hid, "UNREL59": unrel, "hidden_bases": sorted(hidden), "relations": rels,
               "note": "relations (first or second differences equal another OEIS sequence over 27 terms) found by the evaluator; never given to the engine. HID59 withholds every base with >= 2 dependents"},
              open(os.path.join(OUT, "streams59.json"), "w"), indent=1)
    print("REL59", len(rel), "HID59", len(hid), "hidden bases", len(hidden), "UNREL59", len(unrel))


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build()
    else:
        run(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else None)
