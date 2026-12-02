"""Sleep/abstraction: mine reusable chunks from the system's OWN solutions (no gold programs).
Fragment = connected piece of 2-3 operations of a solution tree; its frontier subtrees become parameters (equal
subtrees -> same parameter, so sharing is kept).  Score = (#tasks containing it) x (ops - 1) = steps saved."""
import sys, json, time, collections, itertools
sys.path.insert(0, ".")
import fast
from fast import OPS, NBASE

IDX = {(n, l): i for i, (n, l, s, o) in enumerate(OPS[:NBASE])}

def op_of(e):
    toks = e[1]
    return IDX[(toks[0], toks[1] if len(toks) > 1 else None)]

def out_type(e):
    if e[0] == "var":
        return None
    return OPS[op_of(e)][3]

def fragments(node, budget=3):
    """yield (frag, params) where frag is nested tuple with ('P', subtree) leaves, up to `budget` ops"""
    if node[0] != "app":
        return
    kids = node[2]
    # each child: either a parameter, or expanded (if app) with its own fragments
    options = []
    for c in kids:
        opts = [(("P", c), 0)]
        if c[0] == "app":
            for f, n in fragments_n(c, budget - 1):
                opts.append((f, n))
        options.append(opts)
    for combo in itertools.product(*options):
        n = 1 + sum(x[1] for x in combo)
        if n <= budget:
            yield ("F", node[1], tuple(x[0] for x in combo)), n

def fragments_n(node, budget):
    if budget < 1:
        return []
    return list(fragments(node, budget))

def canon(frag):
    params = []
    def walk(f):
        if f[0] == "P":
            k = repr(f[1])
            if k not in params:
                params.append(k)
            return ("P", params.index(k))
        return ("F", f[1], tuple(walk(c) for c in f[2]))
    c = walk(frag)
    return c, len(params)

def all_nodes(e):
    if e[0] == "app":
        yield e
        for c in e[2]:
            yield from all_nodes(c)

def param_types(frag):
    """type of each parameter from the operation signatures"""
    t = {}
    def walk(f):
        if f[0] == "P":
            return
        sig = OPS[IDX[(f[1][0], f[1][1] if len(f[1]) > 1 else None)]][2]
        for c, ty in zip(f[2], sig):
            if c[0] == "P":
                t.setdefault(c[1], ty)
            else:
                walk(c)
    walk(frag)
    return t

def to_macro(frag, npar):
    t = param_types(frag)
    types = [t[i] for i in range(npar)]
    if types == ["L"]:
        sig, remap = "L", {0: -1}
    elif types == ["L", "L"]:
        sig, remap = "LL", {0: -1, 1: -2}
    elif types == ["I", "L"]:
        sig, remap = "IL", {0: -1, 1: -2}
    elif types == ["L", "I"]:
        sig, remap = "IL", {0: -2, 1: -1}
    else:
        return None
    steps = []
    def emit(f):
        if f[0] == "P":
            return remap[f[1]]
        refs = [emit(c) for c in f[2]]
        op = IDX[(f[1][0], f[1][1] if len(f[1]) > 1 else None)]
        steps.append([op, refs[0], refs[1] if len(refs) > 1 else refs[0]])
        return len(steps) - 1
    emit(frag)
    out = OPS[steps[-1][0]][3]
    return {"sig": sig, "out": out, "steps": steps}

if __name__ == "__main__":
    cur = json.load(open("curriculum.json")); M = int(sys.argv[1]); minc = int(sys.argv[2])
    t0 = time.process_time(); sols = []
    fast.synthesize(cur[0]["inputs"], cur[0]["outputs"], time_limit=2)
    for d in cur:                                     # WAKE: own solutions only
        e = fast.synthesize(d["inputs"], d["outputs"], max_stmts=5, time_limit=5.0)
        if e is not None:
            sols.append(e)
    wake = time.process_time() - t0
    cnt = collections.Counter(); ex = {}
    for ti, e in enumerate(sols):                     # SLEEP: compression
        seen = set()
        for node in all_nodes(e):
            for frag, n in fragments(node):
                if n < 2:
                    continue
                c, npar = canon(frag)
                if npar == 0 or npar > 2 or c in seen:
                    continue
                seen.add(c); cnt[c] += 1; ex[c] = (n, npar)
    scored = sorted(((cnt[c] * (ex[c][0] - 1), cnt[c], c) for c in cnt if cnt[c] >= minc), reverse=True)
    macros = []
    for gain, k, c in scored:
        m = to_macro(c, ex[c][1])
        if m is None:
            continue
        m["count"] = k; m["gain"] = gain; m["frag"] = repr(c)[:160]
        macros.append(m)
        if len(macros) >= M:
            break
    json.dump(macros, open(f"macros_{M}.json", "w"), indent=0)
    print(json.dumps({"curriculum": len(cur), "solved_by_self": len(sols), "wake_cpu": round(wake, 1),
                      "fragments": len(cnt), "macros": len(macros),
                      "top": [(m["count"], m["frag"][:90]) for m in macros[:6]]}, ensure_ascii=False))
