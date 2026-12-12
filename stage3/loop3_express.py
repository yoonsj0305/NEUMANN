"""Bounded expressibility (exact, not budget-limited): enumerate ALL programs by size with observational equivalence on
the 8 training inputs, level by level, until a level cannot be completed in the time limit. If no program of size <= s
matches the training pairs, then no program of size <= s over that basis agrees with the task on those pairs (PROVED,
bounded: the statement is about size <= s only). Enumeration with observational equivalence is complete for this
claim: any program's value vector at each node equals the vector of a kept program of no greater size."""
import sys, time, json
import loop2, loop3, loop3_suite as S
from loop2 import safe


PROGRESS = {"complete_size": 0, "counts": {}}


def exhaustive(task, vocab_u, inv, tlimit, max_size=12):
    # all labeled pairs (train + test + valid): agreement on them is a necessary condition for computing the function,
    # so "no program of size <= s agrees" is a sound bounded inexpressibility statement. Train-only matching is not
    # (a size-7 program matched popcount's 8 training pairs).
    pairs = task["train"] + task["test"] + task["valid"]
    xs = [x for x, _ in pairs]
    target = tuple(y for _, y in pairs)
    big = loop2.DOM["big"]
    bank = {0: [("x", tuple(xs))]}
    seen = {tuple(xs)}
    t0 = time.process_time()
    complete = 0
    counts = {0: 1}
    if tuple(xs) == target:
        return {"found": "x", "size": 0}
    for s in range(1, max_size + 1):
        cur = []
        for op in vocab_u:
            for p, v in bank[s - 1]:
                out = []
                for a in v:
                    b = safe((op, "x"), a, inv)
                    if b is None:
                        out = None; break
                    out.append(b)
                if out is None:
                    continue
                nv = tuple(out)
                if nv in seen:
                    continue
                seen.add(nv); cur.append(((op, p), nv))
                if nv == target:
                    return {"found": repr((op, p)), "size": s}
                if time.process_time() - t0 > tlimit:
                    return {"found": None, "complete_size": complete, "counts": counts}
        for op in loop2.BINARY:
            for s1 in range(0, s):
                for p, v in bank[s1]:
                    for q, w in bank[s - 1 - s1]:
                        try:
                            nv = tuple(loop2.BINARY[op](a, b) for a, b in zip(v, w))
                        except Exception:
                            continue
                        if any(t is None or big(t) for t in nv) or nv in seen:
                            continue
                        seen.add(nv); cur.append(((op, p, q), nv))
                        if nv == target:
                            return {"found": repr((op, p, q)), "size": s}
                    if time.process_time() - t0 > tlimit:
                        return {"found": None, "complete_size": complete, "counts": counts}
        bank[s] = cur
        counts[s] = len(cur)
        complete = s
        PROGRESS.update(complete_size=s, counts=dict(counts))
    return {"found": None, "complete_size": complete, "counts": counts}


if __name__ == "__main__":
    dom, fam, withfix, tlimit, out = sys.argv[1], sys.argv[2], sys.argv[3] == "fix", float(sys.argv[4]), sys.argv[5]
    loop3.set_dom(dom)
    task = S.make_task(loop2.DOM, S.FAMILIES[dom][fam], f"dev1:{fam}")
    import random
    vocab = list(loop2.DOM["U"])
    inv = []
    if withfix:
        rp = random.Random("dev1:probe")
        probes = [loop2.DOM["inp"]["probe"](rp) for _ in range(30)]
        reg = {}
        for g in loop3.small_programs(vocab, inv, probes, k=3):
            vocab.append(loop3.register_fix(g, inv, reg))
    try:
        r = exhaustive(task, vocab, inv, tlimit)
    except MemoryError:
        r = {"found": None, "stopped": "memory (3 GB cap)", **PROGRESS}
    r.update({"domain": dom, "family": fam, "basis_unary": len(vocab), "with_fix_k3": withfix, "tlimit": tlimit})
    json.dump(r, open(out, "w"), indent=1)
    print(json.dumps(r))
