"""LOOP-1 (2026-12-07): two falsifiable predictions of ARCHITECTURE.md (copied from the frozen loop0.py and extended).
  P1: the gain of turning discoveries into operators scales with how much the world reuses structure; in a world with
      no reuse (same difficulty, no hierarchy) it vanishes.
  P2: concepts chosen by description length (shared sub-programs that shorten the experience, the MDL rule) add to
      whole solutions as operators.
World types: hier (every level calls the level below: LOOP-0), mixed (half the concepts do), flat (none do; concepts
are base-only programs as long as the hierarchical ones expand to).
Conditions: F (no learning), L (whole verified solutions), M (L + MDL-refactored shared sub-programs),
S (MDL-refactored shared sub-programs only: pure compression of the past, no anticipation).

--- LOOP-0 header follows ---
LOOP-0 (2026-12-07): does discovery compound?

First principles. Searching for a program of description length L over b choices costs ~b^L. Knowledge is the only
thing that lowers the exponent: if a discovered structure becomes one symbol, a program that uses it gets shorter.
If the world's problems are built from each other (as knowledge is: lemmas, then theorems), each discovery shortens the
next search, and the cost per new level stays flat while uninformed search grows exponentially with level.

The world: a hidden hierarchy of concepts over generic list operations (random, from a seed; level k concepts call a
level k-1 concept). Each concept is one problem: 8 input/output examples. A solution counts only if it is exact on 20
held-out LONGER inputs (strict judge). The solver never sees the hierarchy.

Solver = bottom-up enumeration by cost with observational-equivalence pruning (a strong classical synthesizer: same
for every condition). Conditions differ only in what they learn between cycles:
  F   nothing (flat)
  L   each verified solution becomes a new one-argument operator  f(u) = program[x := u]
  LP  L + a prior: operator costs from how often each operator appears in verified solutions
  R   control: as many operators as L adds, but random programs of the same sizes (vocabulary growth, no discovery)
Everything is pure data (programs are tuples); no learned weights other than counts.
"""
import json, math, random, sys, time, hashlib

# ---------------------------------------------------------------- the generic base language
MAXLEN = 48


def _il(a, b):
    out = []
    for i in range(max(len(a), len(b))):
        if i < len(a): out.append(a[i])
        if i < len(b): out.append(b[i])
    return tuple(out)


UNARY = {
    "rev": lambda a: a[::-1], "sort": lambda a: tuple(sorted(a)), "tail": lambda a: a[1:], "init": lambda a: a[:-1],
    "evens": lambda a: a[::2], "odds": lambda a: a[1::2], "rotl": lambda a: a[1:] + a[:1], "rotr": lambda a: a[-1:] + a[:-1],
    "dup": lambda a: tuple(t for t in a for _ in (0, 1)), "dedup": lambda a: tuple(dict.fromkeys(a)),
    "head": lambda a: a[:1], "last": lambda a: a[-1:], "inc": lambda a: tuple((t + 1) % 4 for t in a),
}
BINARY = {"cat": lambda a, b: a + b, "il": _il}


def run(prog, x, inv):
    """prog: "x" | (op, child) | (op, c1, c2) | ("I", k, child)"""
    if prog == "x":
        return x
    if prog[0] == "I":
        return run(inv[prog[1]], run(prog[2], x, inv), inv)
    if len(prog) == 2:
        return UNARY[prog[0]](run(prog[1], x, inv))
    return BINARY[prog[0]](run(prog[1], x, inv), run(prog[2], x, inv))


def size(prog, inv=None, expand=False):
    if prog == "x":
        return 0
    if prog[0] == "I":
        return (size(inv[prog[1]], inv, True) if expand else 1) + size(prog[2], inv, expand)
    return 1 + sum(size(c, inv, expand) for c in prog[1:])


# ---------------------------------------------------------------- the hidden world
def make_world(seed, levels=6, per_level=5, wtype="hier"):
    r = random.Random(seed + ":" + wtype)
    p_call = {"hier": 1.0, "mixed": 0.5, "flat": 0.0}[wtype]
    p_avail = 0.0 if wtype == "flat" else 0.15
    concepts = []                                   # (level, program over base ops + hidden concept calls)
    probe = [tuple(r.randrange(4) for _ in range(r.randint(1, 8))) for _ in range(40)]
    hid = []                                        # hidden concept bodies, indexable by ("I", k, u)

    def rand_prog(sz, must, avail):
        """a random program of `sz` operator nodes; `must` (a hidden concept index) is called at least once"""
        def gen(n, need):
            if n == 0:
                return "x"
            if need and (n == 1 or r.random() < 0.5):
                return ("I", need, gen(n - 1, None))
            if r.random() < 0.25 and n >= 2:
                k = r.randint(0, n - 2)
                op = r.choice(list(BINARY))
                left_needs = need if (k > 0 and r.random() < 0.5) else None
                return (op, gen(k, left_needs), gen(n - 1 - k, None if left_needs else need))
            if avail and r.random() < p_avail:
                return ("I", r.choice(avail), gen(n - 1, need))
            return (r.choice(list(UNARY)), gen(n - 1, need))
        return gen(sz, must)

    seen = set()
    for lv in range(1, levels + 1):
        prev = [i for i, (l, _) in enumerate(concepts) if l == lv - 1]
        got, tries = 0, 0
        while got < per_level and tries < 5000:
            tries += 1
            if prev and r.random() < p_call:      # built on the level below
                p = rand_prog(r.randint(3, 4), r.choice(prev), [i for i, (l, _) in enumerate(concepts) if l < lv])
            else:                                  # no reuse: as long as a level-lv concept expands to (~3 per level)
                p = rand_prog(r.randint(3 * lv - 1, 3 * lv + 1) if lv > 1 else r.randint(3, 4), None,
                              [] if wtype == "flat" else [i for i, (l, _) in enumerate(concepts) if l < lv])
            if p == "x":
                continue
            try:
                outs = tuple(run(p, x, hid) for x in probe)
            except Exception:
                continue
            if any(len(o) > MAXLEN or len(o) == 0 for o in outs) or outs in seen:
                continue
            if all(o == x for o, x in zip(outs, probe)):
                continue
            if len({o for o in outs}) < 20:          # not nearly constant
                continue
            seen.add(outs)
            concepts.append((lv, p)); hid.append(p); got += 1
    return concepts, hid


def make_task(prog, hid, seed):
    r = random.Random(seed)
    tr = [tuple(r.randrange(4) for _ in range(r.randint(1, 6))) for _ in range(8)]
    te = [tuple(r.randrange(4) for _ in range(r.randint(8, 14))) for _ in range(20)]
    fin = [tuple(r.randrange(4) for _ in range(r.randint(20, 30))) for _ in range(20)]   # the final judge: never seen
    return {"train": [(x, run(prog, x, hid)) for x in tr], "test": [(x, run(prog, x, hid)) for x in te],
            "final": [(x, run(prog, x, hid)) for x in fin]}


# ---------------------------------------------------------------- the solver (identical in every condition)
def solve(task, vocab_u, inv, budget_nodes, costs):
    """bottom-up by cost, observational equivalence on the training inputs. vocab_u: unary operator names (base ops
    and ("I", k) inventions); costs: operator -> integer cost. Returns (program or None, nodes generated)."""
    xs = [x for x, _ in task["train"]]
    target = tuple(y for _, y in task["train"])
    bank = {0: [("x", tuple(xs))]}
    seen = {tuple(xs)}
    nodes = 0
    maxc = 0
    un = [(op, costs[op]) for op in vocab_u]
    bi = [(op, costs[op]) for op in BINARY]

    def emit(prog, vals, c):
        nonlocal nodes
        nodes += 1
        if vals in seen:
            return None
        seen.add(vals)
        bank.setdefault(c, []).append((prog, vals))
        if vals == target:
            try:
                if all(run(prog, x, inv) == y for x, y in task["test"]):
                    return prog
            except Exception:
                return None
        return None

    def ap1(op, v):
        out = []
        for a in v:
            b = run((op, "x"), a, inv) if not isinstance(op, tuple) else run(inv[op[1]], a, inv)
            if len(b) > MAXLEN:
                return None
            out.append(b)
        return tuple(out)

    for C in range(1, 40):
        for op, c in un:
            if c > C:
                continue
            for prog, v in list(bank.get(C - c, ())):
                nv = ap1(op, v)
                if nv is None:
                    continue
                p = ("I", op[1], prog) if isinstance(op, tuple) else (op, prog)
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
                        nv = tuple(BINARY[op](a, b) for a, b in zip(v1, v2))
                        if any(len(t) > MAXLEN for t in nv):
                            continue
                        hit = emit((op, p1, p2), nv, C)
                        if hit:
                            return hit, nodes
                        if nodes >= budget_nodes:
                            return None, nodes
    return None, nodes


def subtrees(prog, out):
    if prog == "x":
        return
    out.append(prog)
    for c in (prog[2:] if prog[0] == "I" else prog[1:]):
        subtrees(c, out)


def mdl_candidates(solutions, inv, k=3):
    """shared sub-programs that shorten the experience: gain = occ*(size-1) - size (each use shrinks to one symbol;
    the definition costs its size). Counted once per solution; size >= 2; not already an operator."""
    occ = {}
    for prog in solutions:
        seen = []
        subtrees(prog, seen)
        for t in set(seen):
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


def uses(prog, acc):
    if prog == "x":
        return
    if prog[0] == "I":
        acc.append(("I", prog[1])); uses(prog[2], acc); return
    acc.append(prog[0])
    for c in prog[1:]:
        uses(c, acc)


# ---------------------------------------------------------------- the loop
import os
NOPROMOTE = [int(z) for z in os.environ.get("NOPROMOTE", "").split(",") if z]


def run_condition(cond, world_seed, cycles, budget_nodes, log, grow=False, cap=960000, wtype="hier"):
    concepts, hid = make_world(world_seed, wtype="hier" if wtype == "sparse" else wtype)
    all_solutions = []
    tasks = [make_task(p, hid, f"{world_seed}:{i}") for i, (_, p) in enumerate(concepts)]
    if wtype == "sparse":                          # the world poses only half of its concepts as tasks; the rest
        rp = random.Random(f"{world_seed}:pose")   # exist only inside the posed ones and must be found by the solver
        posed = [i for i in range(len(tasks)) if rp.random() < 0.5]
    else:
        posed = list(range(len(tasks)))
    levels = [lv for lv, _ in concepts]
    inv = []                                       # the solver's own operators (never the hidden ones)
    vocab = list(UNARY)
    counts = {}
    solved = {}
    rr = random.Random(f"R:{world_seed}")
    hist = []
    for cyc in range(cycles):
        def cost(op):
            if cond != "LP":
                return 2 if op in UNARY or op in BINARY else 2     # one invention = one base operator
            n = sum(counts.values()) + 1e-9
            p = (counts.get(op, 0) + 0.5) / (n + 0.5 * (len(vocab) + len(BINARY)))
            return max(1, min(6, round(-math.log2(p))))
        costs = {op: cost(op) for op in vocab + list(BINARY)}
        t0 = time.process_time()
        new, nodes_c, cyc_solved = [], 0, []
        b_now = budget_nodes
        for i, t in enumerate(tasks):
            if i in solved or i not in posed:
                continue
            prog, nodes = solve(t, vocab, inv, b_now, costs)
            nodes_c += nodes
            if prog is not None:
                solved[i] = {"cycle": cyc, "nodes": nodes, "size": size(prog), "expanded": size(prog, inv, True),
                             "level": levels[i], "final_exact": all(run(prog, x, inv) == y for x, y in t["final"])}
                cyc_solved.append(i)
                solved[i]["_prog"] = prog
                new.append(prog)
        cpu = time.process_time() - t0
        # learning between cycles
        all_solutions += new
        if cond in ("M", "S"):                    # the MDL rule over everything verified so far
            for t in mdl_candidates(all_solutions, inv):
                inv.append(t); vocab.append(("I", len(inv) - 1))
        if cond in ("L", "LP", "M"):
            for prog in new:
                if any(solved[j].get("_prog") is prog for j in NOPROMOTE if j in solved):
                    continue
                inv.append(prog); vocab.append(("I", len(inv) - 1))
                acc = []; uses(prog, acc)
                for op in acc:
                    counts[op] = counts.get(op, 0) + 1
                counts[("I", len(inv) - 1)] = counts.get(("I", len(inv) - 1), 0) + 1
        elif cond == "R":
            for prog in new:                       # same number and sizes, random content
                k = max(1, size(prog))
                def g(n):
                    if n == 0:
                        return "x"
                    if rr.random() < 0.2 and n >= 2:
                        a = rr.randint(0, n - 2)
                        return (rr.choice(list(BINARY)), g(a), g(n - 1 - a))
                    op = rr.choice(vocab)
                    return ("I", op[1], g(n - 1)) if isinstance(op, tuple) else (op, g(n - 1))
                inv.append(g(k)); vocab.append(("I", len(inv) - 1))
        hist.append({"cycle": cyc, "solved_now": [levels[i] for i in cyc_solved], "nodes": nodes_c, "cpu": round(cpu, 2),
                     "vocab": len(vocab), "total_solved": len(solved), "budget": budget_nodes})
        if grow and not cyc_solved:                # nothing new: think longer next time (doubling, capped)
            budget_nodes = min(cap, budget_nodes * 2)
        if len(solved) == len(posed) or (not cyc_solved and budget_nodes >= cap and grow and hist[-1]["budget"] >= cap):
            break
        log(f"{cond} w{world_seed} cycle {cyc}: +{len(cyc_solved)} (levels {sorted(levels[i] for i in cyc_solved)}) "
            f"total {len(solved)}/{len(posed)} nodes {nodes_c} cpu {cpu:.1f}s vocab {len(vocab)}")
    return {"cond": cond, "world": world_seed, "levels": levels, "posed": posed, "solved": solved, "hist": hist,
            "by_level": {lv: sum(1 for i in solved if levels[i] == lv) for lv in sorted(set(levels))},
            "cpu": round(sum(h["cpu"] for h in hist), 2), "nodes": sum(h["nodes"] for h in hist)}


if __name__ == "__main__":
    cond, world, cycles, budget, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    grow = len(sys.argv) > 6 and sys.argv[6] == "grow"
    wtype = sys.argv[7] if len(sys.argv) > 7 else "hier"
    cap = int(sys.argv[8]) if len(sys.argv) > 8 else 960000
    res = run_condition(cond, world, cycles, budget, lambda s: print(s, flush=True), grow=grow, cap=cap, wtype=wtype)
    res["wtype"] = wtype
    for v in res["solved"].values():
        v.pop("_prog", None)
    json.dump(res, open(out, "w"), default=str)
