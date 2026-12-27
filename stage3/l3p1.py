"""AR58 P1-P3 (contract results/L3/L3_AR58_CONTRACT.md): residual-based multi-layer concept formation on external
streams. Uses only the existing primitives (reference, composition, well-founded self-reference) and the AR55
enumerator; no new operation. Analysis code: nothing here is used by the engine.

Structures over a table y (fit = first 16 terms; judged on the next 14):
  T  y(n) = t(n, y(n-1), y(n-2), y(n-3) [, K(n)])          direct relation; K one concept at a time (a quantity)
  R  y(n) = q(n) + S(n), q in {y(n-1), K(n)}                S an auxiliary function inferred from the residual table
                                                              y - q (not observed), solved by the same procedure
A table is solved when a structure reproduces the fit; executions unfold from the fit (and, for S, from its residual).
Concepts: every solved table's structure becomes a candidate concept (task laws; in ML also the auxiliaries S, which are
formed, unobserved functions). Promotion: used in >= 2 distinct later tasks; a candidate unused for W tasks leaves the
active set (kept, not deleted).
Arms: FIX (direct, no concepts) / STD (direct with concepts as quantities, no residual = the same-language standard
synthesizer without decomposition) / NOLAYER (residual depth 1 from base quantities only; task laws as concepts, formed
auxiliaries not kept) / ML (residual depth <= 2, concepts usable inside residual solving, formed auxiliaries kept) /
HUMAN (FIX + the evaluator's related sequence given as a concept, upper reference) / MLREMOVE (ML, concepts emptied at
the stream's midpoint). Usage: python3 l3p1.py build | run <stream> <arm> <outdir>"""
import json, os, random, sys, time, itertools
import loop2, loop3
import l3s7_axiom as S7
from l3f55 import enum_first, ev, ops

CPU, DMAX, W = 20.0, 2, 30
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar58")


# ---------------------------------------------------------------- execution
class Fn:
    """an executable function on n >= its first index: a base table plus a structure"""
    def __init__(self, base, struct, lib):
        self.base, self.struct, self.lib = dict(base), struct, lib
        self.memo = dict(base)
        self.lo = min(base)
        if struct[0] == "R":
            _, q, cid, sub = struct
            self.sub = sub                                    # sub is an Fn over the residual table

    def __call__(self, n):
        if n in self.memo:
            return self.memo[n]
        if n < self.lo:
            return None
        top = max(self.memo)
        for m in range(top + 1, n + 1):
            v = self.step(m)
            if v is None:
                return None
            self.memo[m] = v
        return self.memo.get(n)

    def step(self, m):
        s = self.struct
        if s[0] == "T":
            _, t, cid = s
            env = {"x": m, "r1": self.memo.get(m - 1), "r2": self.memo.get(m - 2), "r3": self.memo.get(m - 3)}
            if cid is not None:
                env["z"] = self.lib[cid](m)
            return ev(t, env)
        _, q, cid, sub = s
        qv = self.memo.get(m - 1) if q == "r1" else self.lib[cid](m)
        sv = self.sub(m)
        if qv is None or sv is None:
            return None
        return None if loop2.DOM["big"](qv + sv) else qv + sv


def dl(vals):
    return sum(S7.vbits(v) for v in vals)


# ---------------------------------------------------------------- solving
def direct(tab, lib, cids, t_end):
    """shortest direct relation: first each concept with a tiny relation (<= 2 operations, the concept as a quantity),
    then the base quantities with the main budget, then concepts with larger relations; the smallest found is kept"""
    ns = sorted(tab)
    xs = [n for n in ns if n - 3 in tab]
    if len(xs) < 5:
        return None
    ys = tuple(tab[n] for n in xs)
    base = {"x": tuple(xs), "r1": tuple(tab[n - 1] for n in xs), "r2": tuple(tab[n - 2] for n in xs), "r3": tuple(tab[n - 3] for n in xs)}
    zs = {}
    for cid in cids:
        zv = tuple(lib[cid](n) for n in xs)
        if all(v is not None for v in zv):
            zs[cid] = zv
    found = []
    for cid, zv in zs.items():
        if time.process_time() > t_end:
            break
        t = enum_first(dict(base, z=zv), ys, min(t_end, time.process_time() + 0.2), max_ops=2, need=["z"])
        if t is not None:
            found.append(("T", t, cid))
    if found and min(ssize(f) for f in found) <= 1:
        return min(found, key=ssize)
    t = enum_first(base, ys, min(t_end, time.process_time() + max(0.2, (t_end - time.process_time()) / (1 + (1 if zs else 0)))))
    if t is not None:
        found.append(("T", t, None))
    if not found:
        for cid, zv in zs.items():
            if time.process_time() > t_end:
                break
            left = t_end - time.process_time()
            t = enum_first(dict(base, z=zv), ys, time.process_time() + max(0.05, left / max(1, len(zs))), need=["z"])
            if t is not None:
                found.append(("T", t, cid)); break
    return min(found, key=ssize) if found else None


def ssize(st):
    """description size of a structure: operations, +1 for a concept or a residual step (the residual table itself is
    implied by the observations and costs nothing extra)"""
    if st[0] == "T":
        return ops(st[1]) + (0 if st[2] is None else 1)
    return 1 + (0 if st[2] is None else 1) + ssize(st[3][1])


def solve(tab, lib, cids, depth, arm, t_end, formed):
    """returns the shortest structure found for the table (direct, or residual + auxiliary) or None.
    formed collects (residual table, sub-structure) pairs of the chosen structure"""
    s = direct(tab, lib, cids if arm != "FIX" else [], time.process_time() + (t_end - time.process_time()) / 2
               if arm in ("NOLAYER", "ML") and depth < (1 if arm == "NOLAYER" else DMAX) else t_end)
    if arm in ("FIX", "STD", "HUMAN") or depth >= (1 if arm == "NOLAYER" else DMAX) or (s is not None and ssize(s) <= 1):
        return s
    ns = sorted(tab)
    cands = []
    res = {n: tab[n] - tab[n - 1] for n in ns if n - 1 in tab}
    cands.append(("r1", None, res))
    for cid in (cids if arm == "ML" or (arm == "NOLAYER" and depth == 0) else []):
        kv = {n: lib[cid](n) for n in ns}
        if all(v is not None for v in kv.values()):
            cands.append(("z", cid, {n: tab[n] - kv[n] for n in ns}))
    cands = [(q, c, r) for q, c, r in cands if len(r) >= 8 and min(r.values()) >= 0 and dl(r.values()) < dl([tab[n] for n in r])]
    cands.sort(key=lambda c: dl(c[2].values()))
    best = s
    for q, cid, r in cands:
        if time.process_time() > t_end:
            break
        sub_cids = cids if arm == "ML" else []
        sub_formed = []
        sub = solve(r, lib, sub_cids, depth + 1, arm, t_end, sub_formed)
        if sub is not None:
            cand = ("R", q, cid, (r, sub))
            if best is None or ssize(cand) < ssize(best):
                best = cand; chosen = sub_formed + [(r, sub)]
    if best is not None and best[0] == "R":
        formed.extend(chosen)
    return best


def build_fn(tab, struct, lib):
    if struct[0] == "R":
        _, q, cid, (r, sub) = struct
        return Fn(tab, ("R", q, cid, build_fn(r, sub, lib)), lib)
    return Fn(tab, struct, lib)


def uses(struct):
    """concept ids used anywhere in the structure"""
    if struct[0] == "T":
        return {struct[2]} - {None}
    _, q, cid, (r, sub) = struct
    return ({cid} - {None}) | uses(sub)


def residual_layers(struct):
    return 0 if struct[0] == "T" else 1 + residual_layers(struct[3][1])


def show(struct):
    if struct[0] == "T":
        return f"T[{repr(struct[1])}{'' if struct[2] is None else ', z=' + str(struct[2])}]"
    _, q, cid, (r, sub) = struct
    return f"R[{q if cid is None else 'z=' + str(cid)} + {show(sub)}]"


# ---------------------------------------------------------------- streams
def run(stream, arm, outdir):
    data = json.load(open(os.path.join(OUT, "streams.json")))
    tasks = data[stream]
    human = data.get("human", {})
    loop3.set_dom("nat")
    lib, meta = {}, {}                                    # cid -> Fn; cid -> {kind, depth, source, used_by, born, last}
    rows = []
    for i, o in enumerate(tasks):
        if arm == "MLREMOVE" and i == len(tasks) // 2:
            lib.clear(); meta.clear()
        off, vals = o["offset"], o["terms"]
        tab = {off + j: vals[j] for j in range(16)}
        judged = {off + j: vals[j] for j in range(16, 30)}
        active = [] if arm == "HUMAN" else [c for c in lib if meta[c]["promoted"] or i - meta[c]["last"] <= W]
        if arm == "HUMAN":
            lib = {}
            active = []
            for b in human.get(o["id"], []):
                bt = {b["offset"] + j: v for j, v in enumerate(b["terms"])}
                lib["H" + b["id"]] = (lambda bt: lambda n: bt.get(n))(bt)
                active.append("H" + b["id"])
            cids_for = active
        else:
            cids_for = active
        t0 = time.process_time()
        formed = []
        s = None
        if arm == "HUMAN":
            s = direct(tab, lib, cids_for, t0 + CPU)
        else:
            s = solve(tab, lib, cids_for, 0, "ML" if arm == "MLREMOVE" else arm, t0 + CPU, formed)
        cpu = time.process_time() - t0
        verdict, used, layers, used_formed = "UNSOLVED", [], 0, False
        if s is not None:
            f = build_fn(tab, s, lib)
            ok = all(f(n) == y for n, y in judged.items())
            verdict = "VERIFIED" if ok else "WRONG"
            used = sorted(uses(s)); layers = residual_layers(s)
            used_formed = any(meta.get(c, {}).get("kind") == "formed" for c in used)
            for c in used:
                if c in meta:
                    meta[c]["used_by"].add(o["id"]); meta[c]["last"] = i
                    if len(meta[c]["used_by"]) >= 2:
                        meta[c]["promoted"] = True
            if arm not in ("FIX", "HUMAN"):
                dep = 1 + max([meta[c]["depth"] for c in used if c in meta] or [0])
                cid = f"L{o['id']}"
                lib[cid] = f; meta[cid] = {"kind": "law", "depth": dep, "source": o["id"], "used_by": set(), "born": i, "last": i, "promoted": False}
                if arm in ("ML", "MLREMOVE"):
                    for k, (r, sub) in enumerate(formed):
                        fid = f"F{o['id']}_{k}"
                        lib[fid] = build_fn(r, sub, lib)
                        meta[fid] = {"kind": "formed", "depth": dep, "source": o["id"], "used_by": set(), "born": i, "last": i, "promoted": False}
        rows.append({"i": i, "id": o["id"], "role": o.get("role"), "verdict": verdict, "cpu": round(cpu, 3),
                     "struct": show(s) if s else None, "used": used, "used_formed": used_formed, "layers": layers,
                     "concept_depth_used": max([meta[c]["depth"] for c in used if c in meta] or [0]),
                     "active": len(cids_for), "library": len(lib)})
        print(stream, arm, i, o["id"], verdict, round(cpu, 2), rows[-1]["struct"], flush=True)
    os.makedirs(outdir, exist_ok=True)
    json.dump({"rows": rows, "promoted": [c for c in meta if meta[c]["promoted"]],
               "formed": [c for c in meta if meta[c]["kind"] == "formed"]}, open(os.path.join(outdir, f"{stream}_{arm}.json"), "w"), indent=1)


# ---------------------------------------------------------------- build (evaluator side; relations never reach the engine)
def build():
    import pickle, re
    D, pairs = pickle.load(open("/tmp/rel.pkl", "rb"))
    dep = {}
    for a, b, s, sb in pairs:
        dep.setdefault(a, set()).add(b)
    fam = []                                             # (base, dependent) with the evaluator-found relation Δdependent = base
    for a in sorted(dep):
        for b in sorted(dep[a]):
            fam.append((b, a))
    bases = sorted({b for b, a in fam}); deps = sorted({a for b, a in fam})
    T = lambda aid, role: {"id": aid, "role": role, "offset": D[aid]["off"], "terms": D[aid]["vals"][:30], "name": D[aid]["N"][:100]}
    order = []                                           # REL: every base before the dependents that use it
    for b in bases:
        if b not in deps:
            order.append(T(b, "base"))
    placed = {o["id"] for o in order}
    rest = deps[:]
    while rest:
        nxt = [a for a in rest if all(b in placed or b not in dep.get(a, set()) for b in dep.get(a, set()))] or rest[:1]
        for a in nxt:
            order.append(T(a, "dependent")); placed.add(a); rest.remove(a)
    rel = order
    rev = list(reversed(order))
    used = {o["id"] for o in rel}
    linked = set(used)
    for a, b, s, sb in pairs:
        linked |= {a, b}
    pool = sorted(a for a in D if D[a]["blk"] in ("A007", "A008", "A009") and a not in linked)
    unrel = [T(a, "unrelated") for a in random.Random("AR58-UNREL").sample(pool, len(rel))]
    human = {}
    for b, a in fam:
        human.setdefault(a, []).append({"id": b, "offset": D[b]["off"], "terms": D[b]["vals"][:41]})
    os.makedirs(OUT, exist_ok=True)
    json.dump({"REL": rel, "REV": rev, "UNREL": unrel, "human": human,
               "note": "relations found by the evaluator from data (first differences equal another OEIS sequence over 28 terms); never given to the engine except HUMAN"},
              open(os.path.join(OUT, "streams.json"), "w"), indent=1)
    print("REL", len(rel), "bases", sum(1 for o in rel if o["role"] == "base"), "UNREL", len(unrel), "families", len(fam))


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build()
    else:
        run(sys.argv[2], sys.argv[3], sys.argv[4])
