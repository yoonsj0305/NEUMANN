"""LOOP-2 (2026-12-08): can the system discover an intermediate concept that no task poses, from the observations of
problems it has NOT solved, and does that discovery solve problems nothing else solves? (ARCHITECTURE.md section 8)

World "latent": posed concepts P1 (5) -> hidden H2 (2) -> posed P3 (6, each hidden concept has 3 callers) ->
hidden H4 (2, each calls a P3 concept) -> posed P5 (6). Hidden concepts are never tasks. World "flat": the same number
of posed tasks with base operators only (no latent structure), to measure what learning costs when there is nothing
to find.

Solver: the LOOP-0/1 bottom-up enumerator (cost order, observational equivalence), identical in every condition.
Conditions differ only in what happens between cycles:
  F  nothing                     L  verified solutions become operators (LOOP-0)
  M  L + MDL refactoring (>=2 solved occurrences; LOOP-1)   A  L + every proper sub-program (size>=2) of each solution
  B  L + bidirectional stage on unsolved tasks (backward through self-tabulated inverses, forward pool shared by all
     unsolved tasks, hash meet). Solutions only: the strong "existing method" baseline (witness-function / MITM style)
  J  B + joint latent induction: a forward part c that completes >=2 different unsolved tasks becomes an operator
  O  L + the hidden concepts given as operators from the start (diagnostic only)
Knowledge status: every operator is OBSERVED (verified on unseen inputs: test lengths/values + a validation range);
nothing is PROVED. The final judge range is never used by the learner.

Fixes relative to loop1.py (BUGS.md 2026-12-08): need==0 generator bug; CPU covers the whole cycle; validation range.
"""
import json, math, random, sys, time

DOM = None   # set by set_domain


def _il(a, b):
    out = []
    for i in range(max(len(a), len(b))):
        if i < len(a):
            out.append(a[i])
        if i < len(b):
            out.append(b[i])
    return tuple(out)


def _isqrt(n):
    return math.isqrt(n)


LIST = {
    "U": {"rev": lambda a: a[::-1], "sort": lambda a: tuple(sorted(a)), "tail": lambda a: a[1:], "init": lambda a: a[:-1],
          "evens": lambda a: a[::2], "odds": lambda a: a[1::2], "rotl": lambda a: a[1:] + a[:1],
          "rotr": lambda a: a[-1:] + a[:-1], "dup": lambda a: tuple(t for t in a for _ in (0, 1)),
          "dedup": lambda a: tuple(dict.fromkeys(a)), "head": lambda a: a[:1], "last": lambda a: a[-1:],
          "inc": lambda a: tuple((t + 1) % 4 for t in a)},
    "B": {"cat": lambda a, b: a + b, "il": _il},
    "big": lambda v: len(v) > 48,
    "bad_out": lambda v: len(v) == 0,
    "inp": {"train": lambda r: tuple(r.randrange(4) for _ in range(r.randint(1, 6))),
            "test": lambda r: tuple(r.randrange(4) for _ in range(r.randint(8, 14))),
            "valid": lambda r: tuple(r.randrange(4) for _ in range(r.randint(15, 19))),
            "final": lambda r: tuple(r.randrange(4) for _ in range(r.randint(20, 30))),
            "probe": lambda r: tuple(r.randrange(4) for _ in range(r.randint(1, 30)))},
}


def _universe_list(maxlen=8):
    out = [()]
    frontier = [()]
    for _ in range(maxlen):
        frontier = [t + (s,) for t in frontier for s in range(4)]
        out += frontier
    return out


INT = {
    "U": {"inc": lambda n: n + 1, "dec": lambda n: max(0, n - 1), "dbl": lambda n: 2 * n, "half": lambda n: n // 2,
          "sq": lambda n: n * n, "isqrt": _isqrt, "tri": lambda n: n * (n + 1) // 2,
          "popc": lambda n: bin(n).count("1"), "lg": lambda n: n.bit_length()},
    "B": {"add": lambda a, b: a + b, "sub": lambda a, b: max(0, a - b), "max": max, "min": min},
    "big": lambda v: v > 10 ** 15,
    "bad_out": lambda v: False,
    "inp": {"train": lambda r: r.randrange(0, 16), "test": lambda r: r.randrange(16, 256),
            "valid": lambda r: r.randrange(256, 1024), "final": lambda r: r.randrange(1024, 10 ** 6),
            "probe": lambda r: r.choice([r.randrange(0, 64), r.randrange(64, 10 ** 6)])},
}


def set_domain(name):
    global DOM, UNARY, BINARY
    DOM = {"list": LIST, "int": INT}[name]
    DOM["name"] = name
    UNARY, BINARY = DOM["U"], DOM["B"]
    if "universe" not in DOM:
        DOM["universe"] = _universe_list(7) if name == "list" else list(range(4096))


HIDDEN = []   # oracle bodies (world-global), used by ("H", k, child)


def run(prog, x, inv):
    """prog: "x" | (op, child) | (op, c1, c2) | ("I", k, child) learned op | ("H", k, child) oracle hidden concept"""
    if prog == "x":
        return x
    h = prog[0]
    if h == "I":
        return run(inv[prog[1]], run(prog[2], x, inv), inv)
    if h == "H":
        return run(HIDDEN[prog[1]], run(prog[2], x, inv), HIDDEN)
    if len(prog) == 2:
        return UNARY[h](run(prog[1], x, inv))
    return BINARY[h](run(prog[1], x, inv), run(prog[2], x, inv))


def size(prog, inv=None, expand=False):
    if prog == "x":
        return 0
    if prog[0] in ("I", "H"):
        if expand:
            body = inv[prog[1]] if prog[0] == "I" else HIDDEN[prog[1]]
            return size(body, inv if prog[0] == "I" else HIDDEN, True) + size(prog[2], inv, expand)
        return 1 + size(prog[2], inv, expand)
    return 1 + sum(size(c, inv, expand) for c in prog[1:])


def refs(prog, acc):
    """learned-operator indices a program calls directly"""
    if prog == "x":
        return
    if prog[0] == "I":
        acc.add(prog[1]); refs(prog[2], acc); return
    if prog[0] == "H":
        refs(prog[2], acc); return
    for c in prog[1:]:
        refs(c, acc)


def safe(prog, x, inv):
    try:
        v = run(prog, x, inv)
    except Exception:
        return None
    if v is None or DOM["big"](v):
        return None
    return v


# ---------------------------------------------------------------- worlds
def make_world(seed, wtype="latent"):
    r = random.Random(f"{seed}:{wtype}:{DOM['name']}")
    probe = [DOM["inp"]["probe"](r) for _ in range(40)]
    fin_probe = [DOM["inp"]["final"](r) for _ in range(10)]
    hid = []
    concepts = []   # (level, posed, program over base ops + ("I", k) calls into hid)

    def rand_prog(sz, must):
        def gen(n, need):
            if n == 0:
                return "x"
            if need is not None and (n == 1 or r.random() < 0.5):
                return ("I", need, gen(n - 1, None))
            if r.random() < 0.2 and n >= 2:
                k = r.randint(0, n - 2)
                op = r.choice(list(BINARY))
                left = need if (need is not None and k > 0 and r.random() < 0.5) else None
                return (op, gen(k, left), gen(n - 1 - k, None if left is not None else need))
            return (r.choice(list(UNARY)), gen(n - 1, need))
        return gen(sz, must)

    seen = set()

    def accept(p):
        outs = []
        for x in probe + fin_probe:
            v = safe(p, x, hid)
            if v is None or DOM["bad_out"](v):
                return False
            outs.append(v)
        outs = tuple(outs[:len(probe)])
        if outs in seen or all(o == x for o, x in zip(outs, probe)) or len(set(outs)) < 20:
            return False
        seen.add(outs)
        return True

    if wtype == "latent":
        plan = [(1, True, 5, (3, 4), None), (2, False, 2, (4, 4), "prev"), (3, True, 6, (4, 4), "fan"),
                (4, False, 2, (4, 4), "prev"), (5, True, 6, (4, 4), "fan")]
    else:   # flat: same posed counts, base operators only, lengths like the latent expansions
        plan = [(1, True, 5, (3, 4), None), (3, True, 6, (6, 8), None), (5, True, 6, (8, 10), None)]
    for lv, posed, n, (lo, hi), mode in plan:
        prev = [i for i, (l, _, _) in enumerate(concepts) if l == lv - 1]
        got, tries = 0, 0
        while got < n and tries < 20000:
            tries += 1
            must = None
            if mode == "prev":
                must = r.choice(prev)
            elif mode == "fan":
                must = prev[got % len(prev)]          # each hidden concept gets n/len(prev) = 3 callers
            p = rand_prog(r.randint(lo, hi), must)
            if must is not None:
                a = set(); refs(p, a)
                if must not in a:
                    continue
            if p == "x" or not accept(p):
                continue
            concepts.append((lv, posed, p)); hid.append(p); got += 1
        if got < n:
            raise RuntimeError(f"world {seed} level {lv}: only {got}/{n}")
    return concepts, hid


def make_task(prog, hid, seed):
    r = random.Random(seed)
    t = {}
    for part, n in (("train", 8), ("test", 20), ("valid", 20), ("final", 20)):
        xs, tries = [], 0
        while len(xs) < n and tries < 1000:
            tries += 1
            x = DOM["inp"][part](r)
            if part == "train" and x in xs:
                continue
            if safe(prog, x, hid) is None:
                continue
            xs.append(x)
        t[part] = [(x, run(prog, x, hid)) for x in xs]
    return t


def verify(prog, task, inv):
    for part in ("train", "test", "valid"):
        for x, y in task[part]:
            if safe(prog, x, inv) != y:
                return False
    return True


# ---------------------------------------------------------------- forward solver (identical in all conditions)
def solve(task, vocab_u, inv, budget_nodes, costs):
    xs = [x for x, _ in task["train"]]
    target = tuple(y for _, y in task["train"])
    bank = {0: [("x", tuple(xs))]}
    seen = {tuple(xs)}
    nodes = 0
    un = [(op, costs[op]) for op in vocab_u]
    bi = [(op, costs[op]) for op in BINARY]
    big = DOM["big"]

    def emit(prog, vals, c):
        nonlocal nodes
        nodes += 1
        if vals in seen:
            return None
        seen.add(vals)
        bank.setdefault(c, []).append((prog, vals))
        if vals == target and verify(prog, task, inv):
            return prog
        return None

    def ap1(op, v):
        out = []
        for a in v:
            try:
                b = UNARY[op](a) if not isinstance(op, tuple) else run(op_body(op), a, inv)
            except Exception:
                return None
            if b is None or big(b):
                return None
            out.append(b)
        return tuple(out)

    def op_body(op):
        return inv[op[1]] if op[0] == "I" else HIDDEN[op[1]]

    for C in range(1, 40):
        for op, c in un:
            if c > C:
                continue
            for prog, v in list(bank.get(C - c, ())):
                nv = ap1(op, v)
                if nv is None:
                    continue
                p = (op[0], op[1], prog) if isinstance(op, tuple) else (op, prog)
                hit = emit(p, nv, C)
                if hit:
                    return hit, nodes
                if nodes >= budget_nodes:
                    return None, nodes
        for op, c in bi:
            for c1 in range(0, C - c + 1):
                c2 = C - c - c1
                for p1, v1 in list(bank.get(c1, ())):
                    for p2, v2 in list(bank.get(c2, ())):
                        try:
                            nv = tuple(BINARY[op](a, b) for a, b in zip(v1, v2))
                        except Exception:
                            continue
                        if any(big(t) for t in nv):
                            continue
                        hit = emit((op, p1, p2), nv, C)
                        if hit:
                            return hit, nodes
                        if nodes >= budget_nodes:
                            return None, nodes
    return None, nodes


# ---------------------------------------------------------------- bidirectional stage (B and J)
PRE_CAP = 16      # a value whose preimage set is larger is not backward-traversable through that operator
SET_CAP = 64      # per-example requirement set cap
BACK_DEPTH = 3
MATCH_CAP = 60    # stored verified meet points per task
POOL_CAP = 150000


class Inverses:
    """the system's own relational semantics: each unary operator's graph tabulated on a small universe"""
    def __init__(self):
        self.tab = {}

    def table(self, op, inv):
        key = op if not isinstance(op, tuple) else (op[0], op[1])
        if key in self.tab:
            return self.tab[key]
        pre = {}
        for u in DOM["universe"]:
            if isinstance(op, tuple):
                w = safe((op[0], op[1], "x"), u, inv)
            else:
                try:
                    w = UNARY[op](u)
                except Exception:
                    w = None
            if w is None:
                continue
            lst = pre.setdefault(w, [])
            if len(lst) <= PRE_CAP:
                lst.append(u)
        self.tab[key] = pre
        return pre


def backward_chains(task, vocab_u, inv, invs):
    """requirement sets: for each chain g = op_1(op_2(...op_d(.))) of unary ops, S_j = {v : g(v) = y_j} (within the
    universe), for every training example j. Returns list of (chain outer->inner, tuple of frozensets)."""
    ys = [y for _, y in task["train"]]
    out = [((), tuple(frozenset([y]) for y in ys))]
    frontier = list(out)
    for _ in range(BACK_DEPTH):
        nxt = []
        for chain, sets in frontier:
            for op in vocab_u:
                tab = invs.table(op, inv)
                new = []
                ok = True
                for S in sets:
                    acc = set()
                    for v in S:
                        p = tab.get(v)
                        if not p:
                            continue
                        if len(p) > PRE_CAP:
                            ok = False; break
                        acc.update(p)
                    if not ok or not acc or len(acc) > SET_CAP:
                        ok = False; break
                    new.append(frozenset(acc))
                if ok:
                    nxt.append((chain + (op,), tuple(new)))
        # identical requirements reached by different chains: keep the first (shortest-cost order)
        dedup = {}
        for ch, st in nxt:
            dedup.setdefault(st, ch)
        frontier = [(ch, st) for st, ch in dedup.items()]
        out += frontier
    return out


def wrap(chain, c):
    p = c
    for op in reversed(chain):          # chain is outer -> inner
        p = (op[0], op[1], p) if isinstance(op, tuple) else (op, p)
    return p


def bidir_stage(tasks, unsolved, vocab_u, inv, invs, pool_budget, costs):
    """one forward pool over the union of all unsolved tasks' inputs, met against every task's backward requirements.
    Returns (verified matches [(task index, full program, forward part c)], nodes)."""
    U = [i for i in unsolved]
    if not U:
        return [], 0
    reqs = {}
    for i in U:
        idx = {}
        for chain, sets in backward_chains(tasks[i], vocab_u, inv, invs):
            for v0 in sets[0]:
                idx.setdefault(v0, []).append((chain, sets))
        reqs[i] = idx
    xs, spans = [], {}
    for i in U:
        a = len(xs)
        xs += [x for x, _ in tasks[i]["train"]]
        spans[i] = (a, len(xs))
    bank = {0: [("x", tuple(xs))]}
    seen = {tuple(xs)}
    nodes = 0
    found = {}
    big = DOM["big"]

    allm = {i: [] for i in U}       # every (forward part, chain) that meets task i's requirements on train

    def check(prog, vals):
        for i in U:
            a, b = spans[i]
            cands = reqs[i].get(vals[a])
            if not cands:
                continue
            for chain, sets in cands:
                if all(vals[a + j] in sets[j] for j in range(b - a)):
                    if len(allm[i]) >= MATCH_CAP and i in found:
                        continue
                    full = wrap(chain, prog)
                    if verify(full, tasks[i], inv):        # only verified alternatives are kept
                        if len(allm[i]) < MATCH_CAP:
                            allm[i].append((prog, chain))
                        if i not in found:
                            found[i] = (full, prog)

    def emit(prog, vals, c):
        nonlocal nodes
        nodes += 1
        if vals in seen:
            return
        seen.add(vals)
        bank.setdefault(c, []).append((prog, vals))
        check(prog, vals)

    def ap1(op, v):
        out = []
        for a in v:
            if isinstance(op, tuple):
                b = safe((op[0], op[1], "x"), a, inv)
            else:
                try:
                    b = UNARY[op](a)
                except Exception:
                    b = None
            if b is None or big(b):
                return None
            out.append(b)
        return tuple(out)

    check("x", tuple(xs))
    un = [(op, costs[op]) for op in vocab_u]
    bi = [(op, costs[op]) for op in BINARY]
    for C in range(1, 40):
        if nodes >= pool_budget:
            break
        for op, c in un:
            if c > C:
                continue
            for prog, v in list(bank.get(C - c, ())):
                nv = ap1(op, v)
                if nv is not None:
                    emit((op[0], op[1], prog) if isinstance(op, tuple) else (op, prog), nv, C)
                if nodes >= pool_budget:
                    break
        for op, c in bi:
            for c1 in range(0, C - c + 1):
                for p1, v1 in list(bank.get(c1, ())):
                    for p2, v2 in list(bank.get(C - c - c1, ())):
                        try:
                            nv = tuple(BINARY[op](a, b) for a, b in zip(v1, v2))
                        except Exception:
                            continue
                        if any(big(t) for t in nv):
                            continue
                        emit((op, p1, p2), nv, C)
                        if nodes >= pool_budget:
                            break
    return [(i, full, c) for i, (full, c) in found.items()], allm, nodes


# ---------------------------------------------------------------- concept formation rules
def subtrees(prog, out):
    if prog == "x":
        return
    out.append(prog)
    for c in (prog[2:] if prog[0] in ("I", "H") else prog[1:]):
        subtrees(c, out)


def mdl_candidates(solutions, inv, k=3):
    occ = {}
    for prog in solutions:
        s = []
        subtrees(prog, s)
        for t in set(s):
            occ[t] = occ.get(t, 0) + 1
    have = set(inv)
    cands = []
    for t, o in occ.items():
        sz = size(t)
        if sz < 2 or o < 2 or t in have:
            continue
        g = o * (sz - 1) - sz
        if g > 0:
            cands.append((g, repr(t), t))
    cands.sort(key=lambda z: (-z[0], z[1]))
    return [t for _, _, t in cands[:k]]


def _unary(p):
    return p != "x" and (len(p) == 2 or p[0] in ("I", "H"))


def segments(prog, out):
    """every contiguous chain (length >= 2) of unary operators anywhere in the program, outer -> inner. A segment is a
    one-argument abstraction lambda u. op_1(...op_k(u)): it may sit in the middle of a program, unlike a subtree."""
    if prog == "x":
        return
    if _unary(prog):
        chain, q = [], prog
        while _unary(q):
            chain.append(q[0] if len(q) == 2 else (q[0], q[1]))
            q = q[1] if len(q) == 2 else q[2]
            if len(chain) >= 2:
                out.add(tuple(chain))
        segments(prog[1] if len(prog) == 2 else prog[2], out)
    else:
        for c in prog[1:]:
            segments(c, out)


VERIFIED_CAP = 60
PROBES = []


def joint_induction(tasks, allm, inv, add_op, cyc, k=3):
    """J: the structure shared by the still-unsolved tasks. For every task unsolved at the start of the stage, take
    all its verified alternative programs from the meet (not one canonical solution), collect their segments, and
    score each segment s by the MDL gain over those tasks, n(s)*(|s|-1) - |s| > 0 (n = number of different tasks
    that have a verified program containing s). The best k become operators (status OBSERVED)."""
    per_task = {}
    for i, lst in allm.items():
        segs, nver = set(), 0
        for c, chain in lst:
            full = wrap(chain, c)
            if verify(full, tasks[i], inv):
                segments(full, segs)
                nver += 1
                if nver >= VERIFIED_CAP:
                    break
        if segs:
            per_task[i] = segs
    # agreement by meaning, not spelling: segments are grouped by their behaviour on probe inputs; a group's size is
    # its shortest spelling
    count, rep = {}, {}
    for i, segs in per_task.items():
        for sg in segs:
            b = behaviour(wrap(sg, "x"), inv, PROBES)
            if all(v is None for v in b):
                continue
            count.setdefault(b, set()).add(i)
            if b not in rep or (len(sg), repr(sg)) < (len(rep[b]), repr(rep[b])):
                rep[b] = sg
    cands = []
    for b, ts in count.items():
        sg = rep[b]
        g = len(ts) * (len(sg) - 1) - len(sg)
        if g > 0:
            cands.append((g, len(sg), repr(sg), sg, ts))
    cands.sort(key=lambda z: (-z[0], -z[1], z[2]))
    out = []
    for g, _, _, sg, ts in cands:
        if len(out) >= k:
            break
        idx = add_op(wrap(sg, "x"), "latent", from_tasks=sorted(ts), cycle=cyc, gain=g)
        if idx is not None:
            out.append(idx)
    return out


def behaviour(prog, inv, probes):
    return tuple(safe(prog, x, inv) for x in probes)


# ---------------------------------------------------------------- one run
def run_condition(cond, seed, wtype, cycles=12, budget=30000, cap=960000, log=print):
    if cond.startswith("L") and cond[1:].isdigit():   # compute-matched control: L with cap x k
        cap *= int(cond[1:]); cycles += 4; cond_tag = cond; cond = "L"
    else:
        cond_tag = cond
    global HIDDEN
    concepts, hid = make_world(seed, wtype)
    HIDDEN = hid
    tasks = [make_task(p, hid, f"{seed}:{i}") for i, (_, _, p) in enumerate(concepts)]
    posed = [i for i, (_, ps, _) in enumerate(concepts) if ps]
    levels = [lv for lv, _, _ in concepts]
    hidden_ix = [i for i, (_, ps, _) in enumerate(concepts) if not ps]
    rp = random.Random(f"{seed}:probe")
    probes = [DOM["inp"]["probe"](rp) for _ in range(30)]
    global PROBES
    PROBES = probes
    inv, origin = [], []            # learned operators and where each came from
    vocab = list(UNARY)
    if cond == "O":
        for k in hidden_ix:
            inv.append(("H", k, "x")); origin.append({"kind": "oracle", "hidden": k}); vocab.append(("I", len(inv) - 1))
    beh = {behaviour(p, inv, probes) for p in inv} | {behaviour("x", inv, probes)}
    for op in UNARY:
        beh.add(behaviour((op, "x"), inv, probes))
    invs = Inverses()
    solved, hist, all_solutions = {}, [], []
    used_latent = {}                # task -> True if its solution (transitively) needs a J latent

    def depends_on_latent(prog, memo={}):
        a = set(); refs(prog, a)
        for k in a:
            if origin[k]["kind"] == "latent" or origin[k].get("needs_latent"):
                return True
        return False

    def add_op(prog, kind, **kw):
        b = behaviour(prog, inv, probes)
        if b in beh or all(v is None for v in b):
            return None
        beh.add(b)
        inv.append(prog)
        origin.append(dict(kind=kind, needs_latent=depends_on_latent(prog), status="OBSERVED", **kw))
        vocab.append(("I", len(inv) - 1))
        return len(inv) - 1

    costs = lambda: {op: 2 for op in vocab + list(BINARY)}
    for cyc in range(cycles):
        t0 = time.process_time()
        cs = costs()
        new, nodes_c, cyc_solved = [], 0, []
        for i in posed:
            if i in solved:
                continue
            prog, nodes = solve(tasks[i], vocab, inv, budget, cs)
            nodes_c += nodes
            if prog is not None:
                solved[i] = {"cycle": cyc, "via": "forward", "prog": prog}
                cyc_solved.append(i); new.append(prog)
        latents_now = []
        if cond in ("B", "J"):
            unsolved = [i for i in posed if i not in solved]
            matches, allm, nb = bidir_stage(tasks, unsolved, vocab, inv, invs, min(budget, POOL_CAP), cs)
            nodes_c += nb
            for i, full, c in matches:
                solved[i] = {"cycle": cyc, "via": "bidir", "prog": full, "forward_part": repr(c)}
                cyc_solved.append(i); new.append(full)
            if cond == "J":
                latents_now = joint_induction(tasks, allm, inv, add_op, cyc)
        # learning between cycles
        all_solutions += new
        for i in cyc_solved:
            solved[i]["needs_latent"] = depends_on_latent(solved[i]["prog"])
        if cond in ("L", "M", "A", "B", "J", "O"):
            for i in cyc_solved:
                add_op(solved[i]["prog"], "solution", task=i)
        if cond == "M":
            for t in mdl_candidates(all_solutions, inv):
                add_op(t, "mdl")
        if cond == "A":
            for prog in new:
                s = []
                subtrees(prog, s)
                for t in s:
                    if t != prog and size(t) >= 2:
                        add_op(t, "subprogram")
        cpu = time.process_time() - t0
        hist.append({"cycle": cyc, "solved_now": cyc_solved, "nodes": nodes_c, "cpu": round(cpu, 2),
                     "vocab": len(vocab), "latents": latents_now, "budget": budget, "total": len(solved)})
        log(f"{cond} {wtype} {DOM['name']} {seed} c{cyc}: +{len(cyc_solved)} {[levels[i] for i in cyc_solved]} "
            f"latents {len(latents_now)} total {len(solved)}/{len(posed)} nodes {nodes_c} cpu {cpu:.1f}s vocab {len(vocab)}")
        if len(solved) == len(posed):
            break
        if not cyc_solved and not latents_now:
            if budget >= cap:
                break
            budget = min(cap, budget * 2)
    # final judge (never seen by the learner) and same-state ablation of J's latent concepts
    for i, v in solved.items():
        v["final_exact"] = all(safe(v["prog"], x, inv) == y for x, y in tasks[i]["final"])
        v["level"] = levels[i]
    ablation = None
    if cond == "J":
        lat = {k for k, o in enumerate(origin) if o["kind"] == "latent"}
        dep = {k for k, o in enumerate(origin) if o.get("needs_latent")}
        drop = lat | dep
        keep_vocab = [op for op in vocab if not (isinstance(op, tuple) and op[1] in drop)]
        targets = [i for i, v in solved.items() if v.get("needs_latent")]
        lost = []
        t0 = time.process_time()
        cs = {op: 2 for op in keep_vocab + list(BINARY)}
        for i in targets:
            prog, _ = solve(tasks[i], keep_vocab, inv, cap, cs)
            if prog is None:
                m, _, _ = bidir_stage(tasks, [i], keep_vocab, inv, invs, POOL_CAP, cs)
                if not m:
                    lost.append(i)
        ablation = {"targets": targets, "lost": lost, "cpu": round(time.process_time() - t0, 2)}
    # how each latent relates to the hidden world (diagnostic: behaviour on probes)
    lat_report = []
    hid_beh = {k: behaviour(("H", k, "x"), inv, probes) for k in range(len(hid))}
    for k, o in enumerate(origin):
        if o["kind"] == "latent":
            b = behaviour(inv[k], inv, probes)
            same = [h for h, hb in hid_beh.items() if hb == b]
            lat_report.append({"op": k, "prog": repr(inv[k]), "from_tasks": o["from_tasks"], "cycle": o["cycle"],
                               "equals_concept": same, "equals_posed": [h for h in same if concepts[h][1]],
                               "built_on_latent": o["needs_latent"]})
    for v in solved.values():
        v["prog"] = repr(v["prog"])
    return {"cond": cond_tag, "seed": seed, "wtype": wtype, "domain": DOM["name"], "levels": levels, "posed": posed,
            "hidden": hidden_ix, "solved": solved, "hist": hist, "latents": lat_report, "ablation": ablation,
            "cpu": round(sum(h["cpu"] for h in hist), 2), "nodes": sum(h["nodes"] for h in hist),
            "n_ops": len(inv), "op_kinds": [o["kind"] for o in origin],
            "maxrss_mb": round(__import__("resource").getrusage(__import__("resource").RUSAGE_SELF).ru_maxrss / 1024)}


if __name__ == "__main__":
    cond, dom, wtype, seed, out = sys.argv[1:6]
    set_domain(dom)
    res = run_condition(cond, seed, wtype, log=lambda s: print(s, flush=True))
    json.dump(res, open(out, "w"), default=str)
