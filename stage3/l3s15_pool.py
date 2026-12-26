"""SR15 independent error pool (evaluator side, built before any SR15 critique run; frozen by the SR15 contract).
Generic law mutations that are NOT the critique's neighbour edits (directive 2026-12-12 17:30):
  M1 operator substitution (same arity, substrate tables)   M2 recursion / composition range (h swap, drop an axiom)
  M3 recursion base change (base value -> a substrate op applied to it)   M4 premise swap / deletion
Each correct dev1 law of the frozen-equivalent DX run is mutated. pool: mutants that reproduce every observation and
are wrong on the evaluator's judge (kernel + audit + stress). pool_fit: mutants that reproduce the 48 fit points but
contradict a labelled observation (certainly wrong), used with the fit-only observation view. At most 3 per law each,
one per kind first.
The mutation kind is stored for the report only; the critique receives the law alone.
Usage: python3 l3s15_pool.py DOM"""
import ast, json, sys
import loop2, loop3, l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7
import l3s15_judge as J

OUT = "results/L3/sr15"
FIELDS = {"L2": ["t"], "L4x": list("abpq"), "L3": ["t"], "L4r": list("abpq"), "C1": ["t"], "C2": ["t"],
          "K2": ["t", "c"], "K4": list("abpq") + ["c"]}


def ops(t, path=()):
    if isinstance(t, tuple):
        yield path, t
        for i, c in enumerate(t[1:], 1):
            yield from ops(c, path + (i,))


def rep(t, path, new):
    if not path:
        return new
    l = list(t); l[path[0]] = rep(t[path[0]], path[1:], new); return tuple(l)


def leaf_swap(t, a, b):
    if t == a:
        return b
    return tuple([t[0]] + [leaf_swap(c, a, b) for c in t[1:]]) if isinstance(t, tuple) else t


def mutants(spec, others):
    f = spec["form"]
    for k in FIELDS.get(f, []):
        if spec.get(k) is None:
            continue
        t = X._lit(spec[k])
        for path, node in ops(t):
            table = loop2.UNARY if len(node) == 2 else loop2.BINARY
            for o in table:
                if o != node[0]:
                    sp = dict(spec); sp[k] = X._r(rep(t, path, (o,) + node[1:])); yield "M1", sp
    if f in ("L3", "L4r"):
        for h in loop2.UNARY:
            if h != spec["h"]:
                sp = dict(spec); sp["h"] = h; yield "M2", sp
        for i, (kx, v) in enumerate(spec["base"]):
            for o in loop2.UNARY.values():
                try:
                    w = o(ast.literal_eval(v) if isinstance(v, str) else v)
                except Exception:
                    continue
                if w is None or w == v:
                    continue
                sp = dict(spec); b = [list(e) for e in spec["base"]]; b[i] = [kx, w]; sp["base"] = b; yield "M3", sp
    if f == "L1" and len(spec["axioms"]) > 1:
        for i in range(len(spec["axioms"])):
            sp = dict(spec); sp["axioms"] = spec["axioms"][:i] + spec["axioms"][i + 1:]; yield "M2", sp
    if f == "L1":
        for i, a in enumerate(spec["axioms"]):
            t = X._lit(a)
            for path, node in ops(t):
                table = loop2.UNARY if len(node) == 2 else loop2.BINARY
                for o in table:
                    if o != node[0]:
                        sp = dict(spec); ax = list(spec["axioms"]); ax[i] = repr(rep(t, path, (o,) + node[1:])); sp["axioms"] = ax; yield "M1", sp
    if f == "C2" and len(spec["laws"]) > 1:
        for i in range(len(spec["laws"])):
            sp = dict(spec); sp["laws"] = spec["laws"][:i] + spec["laws"][i + 1:]; yield "M2", sp
    if f in ("C1", "K2", "K4"):
        for k in FIELDS[f]:
            if k != "c" and spec.get(k) is not None and "'r'" in spec[k]:
                sp = dict(spec); sp[k] = X._r(leaf_swap(X._lit(spec[k]), "r", "u")); yield "M4", sp
    if f == "C1":
        for G, cs in others:
            if G != spec.get("concept_family"):
                sp = dict(spec); sp["concept_family"] = G; sp["concept"] = cs; yield "M4", sp


class Slow(Exception):
    pass


def _alarm(*a):
    raise Slow()


def main(dom):
    import resource, signal
    signal.signal(signal.SIGALRM, _alarm)
    resource.setrlimit(resource.RLIMIT_AS, (3 * 2 ** 30, 3 * 2 ** 30))
    loop3.set_dom(dom)
    res = json.load(open(f"results/L3/sr14/runs/DX_{dom}.json"))["results"]
    laws = {k.split("|")[0]: r["spec"] for k, r in res.items() if k.endswith("|dev1") and r["spec"]}
    others = [(G, s) for G, s in laws.items() if s["form"] in ("L1", "L2", "L3", "L4x", "L4r", "C1", "C2")]
    pool, pool_fit, stats = [], [], {}
    for fam, spec in sorted(laws.items()):
        if J.judge(dom, fam, "dev1", spec) != "VERIFIED":
            continue
        obs = Z.ObsB(dom, fam, "dev1")
        st = {"timeout": 0, "generated": 0, "fit_consistent": 0, "obs_consistent": 0, "consistent_wrong": 0, "consistent_equivalent": 0}
        keep, keep_fit, seen = [], [], set()
        for kind, m in mutants(spec, others):
            key = json.dumps(m, sort_keys=True, default=str)
            if key in seen:
                continue
            seen.add(key); st["generated"] += 1
            signal.setitimer(signal.ITIMER_REAL, 5.0)          # evaluator guard: a mutant that takes > 5 s is skipped
            try:
                p = S7.predictor(m)
                if not all(p(x) == y for x, y in obs.fit):
                    continue
                st["fit_consistent"] += 1
                ok = all(p(x) == y for x, y in obs.all)
            except Slow:
                st["timeout"] += 1; continue
            except (Exception, MemoryError):
                continue
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
            if not ok:                        # disagrees with an oracle-labelled observation: certainly wrong
                keep_fit.append((kind, m)); continue
            st["obs_consistent"] += 1
            if J.judge(dom, fam, "dev1", m) == "WRONG":
                st["consistent_wrong"] += 1; keep.append((kind, m))
            else:
                st["consistent_equivalent"] += 1

        def choose(lst):
            chosen, kinds = [], set()
            for kind, m in lst:
                if kind not in kinds and len(chosen) < 3:
                    chosen.append((kind, m)); kinds.add(kind)
            for kind, m in lst:
                if len(chosen) < 3 and (kind, m) not in chosen:
                    chosen.append((kind, m))
            return chosen
        pool += [{"domain": dom, "family": fam, "kind": k, "spec": m, "original": spec} for k, m in choose(keep)]
        pool_fit += [{"domain": dom, "family": fam, "kind": k, "spec": m, "original": spec} for k, m in choose(keep_fit)]
        stats[fam] = st
        print(dom, fam, spec["form"], st, flush=True)
    json.dump({"pool": pool, "pool_fit": pool_fit, "stats": stats, "normals": [{"domain": dom, "family": f, "spec": s} for f, s in sorted(laws.items())]},
              open(f"{OUT}/pool_{dom}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
