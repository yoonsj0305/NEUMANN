"""AR34 offline experiment (contract results/L3/L3_AR34_CONTRACT.md): preimage laws acquired by the discovery engine.
Lifecycle: acquisition (l3invlaw.acquire, once, timed, stored as pure data) -> reuse in every task.
Arms per task (nat, fit of every set + G34 new large-value tasks): ENUM (invent constants, K2 terms per constant, k4 off)
vs BIDIR-L (upward value classes + downward requirements with law preimages, forward-filtered; tabulated fallback only on
ranges <= 20,000, otherwise undecided), then the smallest constant term with an admissible value.
Memory: address-space limit 2.5 GB in this process; a MemoryError is recorded per task.
Usage: python3 l3ar34_offline.py <laws.json> <rows.jsonl> [G34]"""
import json, time, sys, random, resource
resource.setrlimit(resource.RLIMIT_AS, (2500 * 2 ** 20, 2500 * 2 ** 20))
import loop3, loop2
import l3s5_axiom as X, l3pre as P, l3bidir as B, l3invlaw as IL, l3ar25_domain as D
from l3ar32_offline import invent_targeted, enum_k2
from l3ar33_offline import law_fn, hidden_ok, _u

SETS = ["X21", "X22", "eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]


class G:
    """a generated task: same interface as the harness tasks used here"""
    def __init__(self, name, f, fit, hid):
        self.name, self.generation, self.domain, self.function = name, 1, "nat", f
        self._f, self._h = fit, hid

    def _fit(self):
        return self._f

    def _hidden(self, seen):
        return [x for x in self._h if x not in seen]


def g34(seed="AR34-G"):
    """20 new nat tasks: y = t(x, c), t with one r and size <= 3, c in 2..50, x in 1,000..50,000 (values beyond the
    acquisition range 0..300 and beyond the AR33 tables' reach)"""
    loop3.set_dom("nat")
    r = random.Random(seed); out = []
    shp = [t for k in (1, 2, 3) for t in P.shapes(k)]
    while len(out) < 20:
        t = _u(r.choice(shp)); c = r.randrange(2, 51)
        f = (lambda t, c: (lambda x: X.ev_xr(t, x, c)))(t, c)
        xs = [r.randrange(1000, 50001) for _ in range(8)]; hs = [r.randrange(1000, 50001) for _ in range(40)]
        ys = [f(x) for x in xs]
        if any(y is None or y > 10 ** 12 for y in ys) or len(set(ys)) < 3:
            continue
        if any(f(x) is None for x in hs):
            continue
        out.append(G(f"G34-{len(out)}", f, list(zip(xs, ys)), hs))
    return out


def load_laws(p):
    d = json.load(open(p))
    import ast
    return {tuple(k.split("/")): {a: (ast.literal_eval(b) if b not in ("'zero'", "None") else ("zero" if b == "'zero'" else None))
                                  for a, b in v.items()} for k, v in d["laws"].items()}


def main(lawp, out, which):
    laws = load_laws(lawp)
    tasks = g34() if which == "G34" else [t for s in SETS for t in D.tasks_of(s) if t.domain == "nat"]
    fo = open(out, "w")
    for t in tasks:
        fit = [(x, y) for x, y in t._fit() if isinstance(x, int) and isinstance(y, int)]
        if len(fit) < 2:
            continue
        loop3.set_dom("nat")
        xs, ys = tuple(x for x, _ in fit), tuple(y for _, y in fit)
        seen = {x for x, _ in t._fit()}
        row = {"task": t.name, "gen": t.generation}
        try:
            t0 = time.process_time(); spec, nconst, cmax = enum_k2(xs, ys); te = time.process_time() - t0
            R = max(64, 2 * max(list(xs) + list(ys)) + 2)
            K = P.LawPreKnowledge("nat", range(0, R), laws)
            t0 = time.process_time(); res, st = B.constants_for(K, list(xs), list(ys), 3); tb = time.process_time() - t0
            t0 = time.process_time(); tg = invent_targeted(list(xs), set(res)) if res else None; tt = time.process_time() - t0
            et = spec["t"] if spec else None
            if isinstance(et, str) and et not in ("u", "r"):
                import ast
                et = ast.literal_eval(et)          # run 2: a bare leaf ('u' / 'r') is not a literal (run 1 stopped here)
            e_ok = hidden_ok(t, law_fn(et, spec["c_value"]), seen) if spec else None
            g_ok = hidden_ok(t, law_fn(res[tg[1]], tg[1]), seen) if tg else None
            if spec and not tg:
                o = "ENUM only"
            elif tg and not spec:
                o = "BIDIR only"
            elif spec and tg:
                o = "both, same constant" if spec["c_value"] == tg[1] else "both, different constant"
            else:
                o = "neither"
            row.update(outcome=o, enum_c=spec["c_value"] if spec else None, bidir_c=tg[1] if tg else None, enum_hidden_ok=e_ok,
                       bidir_hidden_ok=g_ok, R=R, cpu_enum=round(te, 4), cpu_bidir=round(tb + tt, 4), states=st["states"],
                       used=K.used, tables=len(K.tab))
        except MemoryError:
            row.update(outcome="MEMORY")
        fo.write(json.dumps(row) + "\n"); fo.flush()
    fo.close()


if __name__ == "__main__":
    if sys.argv[1] == "--acquire":
        laws, log, cpu = IL.acquire()
        json.dump({"laws": {f"{k[0]}/{k[1]}": {a: repr(b) for a, b in v.items()} for k, v in laws.items()}, "log": log, "cpu": cpu},
                  open(sys.argv[2], "w"), indent=1)
        print("acquired", len(laws), "cpu", cpu)
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
