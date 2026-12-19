"""AR56 F4 failure-cause audit (contract results/L3/L3_AR56_CONTRACT.md). Analysis only: nothing here is used by the
engine, and no result here is a performance claim (the 102 sequences are analysis material).

For each external sequence that C29R, STD and M54S all failed (OEIS53 + OEIS54, corrected judging):
  language L_A: terms over the leaves n, a(n-1), a(n-2), a(n-3) (the task's own table read at n-k) and the nat base
  operations (5 unary, 7 binary); a structure using lags is executed by unfolding from the fit terms.
  Examples: n with n-3 in the fit (13 points). Search: bottom-up enumeration, complete by size (one term per value
  vector, which is complete for reachability), plus up to MEMBERS members of the class equal to the labels, for
  DIAG_CPU seconds (10 x the 20 s task budget).
Classification (decision rules fixed in the contract):
  information  - two found structures both reproduce the fit and predict differently on the judged terms (the
                 protocol allows no observation outside the fit, so they cannot be separated)
  computation  - a found structure reproduces the fit and every judged term, and no found structure disagrees
  expressivity - no structure reproduces the fit and the enumeration completed every size up to M_MAX
  undetermined - none of the above is established
Usage: python3 l3f4_audit.py <outdir> [shard k/K]"""
import json, os, sys, time
import loop2, loop3

DIAG_CPU, MEMBERS, M_MAX = 200.0, 24, 5
HERE = os.path.dirname(os.path.abspath(__file__))


def _big(v):
    return v is None or loop2.DOM["big"](v)


MEM_PARTIAL = {}


def search(leaves, ys, t_end):
    """returns (members of the label class, completed size, nodes); size = number of operations"""
    U, B = list(loop2.UNARY.items()), list(loop2.BINARY.items())
    seen, lv, members = {}, {0: []}, []
    for name, v in leaves.items():
        if v == ys and len(members) < MEMBERS:
            members.append(name)
        if v not in seen:
            seen[v] = name; lv[0].append(v)
    done, s, nodes = 0, 0, 0
    MEM_PARTIAL.clear(); MEM_PARTIAL.update(members=members, done=0)
    while s < M_MAX:
        s += 1
        cur, aborted = {}, False

        def put(w, t):
            nonlocal nodes
            nodes += 1
            if w == ys and len(members) < MEMBERS:
                members.append(t)
            if w not in seen and w not in cur:
                cur[w] = t
        for v in lv[s - 1]:
            if time.process_time() > t_end:
                aborted = True; break
            t = seen[v]
            for name, op in U:
                try:
                    w = tuple(op(a) for a in v)
                except Exception:
                    continue
                if not any(_big(b) for b in w):
                    put(w, (name, t))
        for a in range(0, s):
            if aborted:
                break
            for v1 in lv[a]:
                if time.process_time() > t_end:
                    aborted = True; break
                t1 = seen[v1]
                for v2 in lv[s - 1 - a]:
                    t2 = seen[v2]
                    for name, op in B:
                        try:
                            w = tuple(op(p, q) for p, q in zip(v1, v2))
                        except Exception:
                            continue
                        if not any(_big(b) for b in w):
                            put(w, (name, t1, t2))
        if aborted:
            return members, done, nodes
        seen.update(cur); lv[s] = list(cur); done = s
        MEM_PARTIAL["done"] = done
    return members, done, nodes


def ev(t, env):
    if isinstance(t, str):
        return env[t]
    a = ev(t[1], env)
    if a is None:
        return None
    try:
        v = loop2.UNARY[t[0]](a) if len(t) == 2 else (lambda b: None if b is None else loop2.BINARY[t[0]](a, b))(ev(t[2], env))
    except Exception:
        return None
    return None if _big(v) else v


def lags(t):
    if isinstance(t, str):
        return {int(t[1:])} if t.startswith("r") else set()
    return set().union(*(lags(c) for c in t[1:]))


def size(t):
    return 0 if isinstance(t, str) else 1 + sum(size(c) for c in t[1:])


def predict(t, fit, upto):
    memo = dict(fit)
    for n in range(max(fit) + 1, upto + 1):
        v = ev(t, {"x": n, "r1": memo.get(n - 1), "r2": memo.get(n - 2), "r3": memo.get(n - 3)})
        if v is None:
            break
        memo[n] = v
    return memo


def unsolved():
    """the 102: OEIS53 / OEIS54 sequences that C29R, STD and M54S all failed (corrected judging)"""
    aud = json.load(open(os.path.join(HERE, "results/L3/essence_audit.json")))
    out = []
    for s in ("OEIS53", "OEIS54"):
        for r in aud[s]["table"]:
            if not any(r[a] == "VERIFIED" for a in ("C29R", "STD", "M54S")):
                out.append((s, r["id"], r["recurrence_in_F"], r["vocab_beyond_base"], r["name"]))
    data = {}
    for s, f in (("OEIS53", "results/L3/ar53/oeis_tasks.json"), ("OEIS54", "results/L3/ar54/oeis54_tasks.json")):
        for o in json.load(open(os.path.join(HERE, f)))["tasks"]:
            data[(s, o["id"])] = o
    return [(s, i, rec, voc, nm, data[(s, i)]) for s, i, rec, voc, nm in out]


def audit(item):
    s, aid, rec, voc, nm, o = item
    loop3.set_dom("nat")
    off, terms = o["offset"], o["terms"]
    fit = {off + i: terms[i] for i in range(16)}
    judged = {off + i: terms[i] for i in range(16, 40)}
    xs = [n for n in sorted(fit) if n - 3 in fit]
    leaves = {"x": tuple(xs), "r1": tuple(fit[n - 1] for n in xs), "r2": tuple(fit[n - 2] for n in xs), "r3": tuple(fit[n - 3] for n in xs)}
    ys = tuple(fit[n] for n in xs)
    t0 = time.process_time()
    try:
        members, done, nodes = search(leaves, ys, t0 + DIAG_CPU)
    except MemoryError:                                # memory bound reached: the level is not completed
        import gc; gc.collect()
        members, done, nodes = MEM_PARTIAL.get("members", []), MEM_PARTIAL.get("done", 0), -1
    cpu = time.process_time() - t0
    good, bad, fitfail = [], [], 0
    for t in members:
        memo = predict(t, fit, max(judged))
        if any(memo.get(n) != y for n, y in fit.items()):
            fitfail += 1; continue                     # reproduces the 13 examples but not the first 3 fit terms' unfold
        (good if all(memo.get(n) == y for n, y in judged.items()) else bad).append(t)
    preds = {repr(tuple(predict(t, fit, max(judged)).get(n) for n in sorted(judged))) for t in good + bad}
    if len(preds) > 1:
        cls = "information"
    elif good:
        cls = "computation"
    elif not members and done >= M_MAX:
        cls = "expressivity"
    else:
        cls = "undetermined"
    return {"set": s, "id": aid, "name": nm[:80], "meta_recurrence": rec, "meta_vocabulary": voc, "class": cls,
            "completed_size": done, "members": len(members), "good": [repr(t) for t in good[:3]], "bad": [repr(t) for t in bad[:3]],
            "n_good": len(good), "n_bad": len(bad), "fitfail": fitfail,
            "good_min_size": min((size(t) for t in good), default=None), "good_lags": sorted(set().union(*(lags(t) for t in good))) if good else [],
            "cpu": round(cpu, 1), "nodes": nodes}


if __name__ == "__main__":
    out = sys.argv[1]
    k, K = (int(a) for a in sys.argv[2].split("/")) if len(sys.argv) > 2 else (0, 1)
    os.makedirs(out, exist_ok=True)
    import resource                                      # one process, bounded memory (a MemoryError ends the level)
    resource.setrlimit(resource.RLIMIT_AS, (int(6.0 * 2 ** 30), int(6.0 * 2 ** 30)))
    items = unsolved()
    rows = []
    inc = os.path.join(out, f"audit_{k}of{K}.jsonl")
    done_ids = {json.loads(l)["id"] for l in open(inc)} if os.path.exists(inc) else set()
    rows = [json.loads(l) for l in open(inc)] if os.path.exists(inc) else []
    for i, it in enumerate(items):
        if i % K != k or it[1] in done_ids:
            continue
        r = audit(it); rows.append(r)
        with open(inc, "a") as fh:
            fh.write(json.dumps(r) + "\n")
        print(r["set"], r["id"], r["class"], r["completed_size"], r["members"], r["n_good"], r["n_bad"], r["cpu"], flush=True)
    json.dump(rows, open(os.path.join(out, f"audit_{k}of{K}.json"), "w"), indent=1)
