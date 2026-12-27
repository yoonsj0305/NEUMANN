"""AR25 C metric: evidence outside the justified domain. Justified domain of a task = the sizes present in the task's given
fit (rel: carrier sizes n in the fit; list: length <= max fit length; nat: value <= max fit value). Counts oracle answers
the engine obtained (trace) outside that domain, per run file. Usage: python3 l3ar25_domain.py <runs_dir> <arm> [sets...]"""
import json, sys, collections
import l3ar_harness as H

SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "X21", "X22", "R24"]


def tup(v):
    return tuple(tup(a) for a in v) if isinstance(v, list) else v


def justified(dom, fit):
    xs = [x for x, _ in fit]
    if dom == "rel":
        ns = {x[0] for x in xs}
        return lambda x: isinstance(x, tuple) and len(x) == 2 and x[0] in ns
    if dom == "list":
        m = max((len(x) for x in xs), default=0)
        return lambda x: isinstance(x, tuple) and len(x) <= m
    if dom == "nat":
        m = max(xs, default=0)
        return lambda x: isinstance(x, int) and x <= m
    return lambda x: True


def tasks_of(which):
    FAMS = ("D1", "D2", "E1", "E2", "R1", "R2", "S1", "TC", "S2", "S3", "S3N", "S4", "S5", "S6", "S6B", "S7", "S8", "S8B", "S9", "S10", "S10B", "S11", "S12", "S12B", "S13", "S13D")
    if which in ("X21", "X22"):
        import l3ar21_tasks
        return l3ar21_tasks.tasks(H.T, seed="AR21-X" if which == "X21" else "AR22-X")
    if which == "R24":
        import l3ar24_tasks
        return l3ar24_tasks.tasks(H.T)
    if which == "L26":
        import l3ar26_tasks
        return l3ar26_tasks.tasks(H.T)
    return H.family_tasks(which) if which in FAMS else H.public_tasks(which)


def measure(runs, arm, sets=SETS):
    out = collections.Counter(); ex = collections.defaultdict(list)
    for s in sets:
        try:
            rows = json.load(open(f"{runs}/{s}_{arm}.json"))
        except FileNotFoundError:
            continue
        T = {(t.name, t.generation): t for t in tasks_of(s)}
        for e in rows:
            t = T.get((e["name"], e["generation"]))
            if t is None or e["domain"] not in ("rel", "list", "nat"):
                continue
            J = justified(e["domain"], t._fit())
            bad = [x for x, _ in e["trace"] if not J(tup(x))]
            out[e["domain"], "tasks"] += 1
            out[e["domain"], "queries"] += len(e["trace"])
            out[e["domain"], "outside"] += len(bad)
            out[e["domain"], "tasks_with_outside"] += bool(bad)
            if bad and (e.get("spec") or {}).get("form") in ("FACT", "STRUCT", "STRUCTURE"):
                out[e["domain"], "outside_in_construct_answer"] += 1
            if bad:
                ex[e["domain"]].append([s, e["name"], e["verdict"], (e.get("spec") or {}).get("form"), len(bad)])
    return {f"{a}:{b}": v for (a, b), v in sorted(out.items())}, ex


if __name__ == "__main__":
    o, ex = measure(sys.argv[1], sys.argv[2], sys.argv[3:] or SETS)
    print(o)
    for d, v in ex.items():
        print(d, len(v), v[:6])
