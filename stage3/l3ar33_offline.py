"""AR33 offline experiment (contract results/L3/L3_AR33_CONTRACT.md): K2 constants for nat.
ENUM (comparison group = incremental synthesis with the same grammar, domain, observations and success condition):
invent every constant term, then K2 terms (size <= 3, k4 off) per constant in size order; first law.
BIDIR: upward value classes + downward requirements through tabulated operations (l3bidir), joint constraint on c at the
leaf, then the smallest constant term with an admissible value (targeted invention, stops at the first).
Verified range per task: [0, R), R = max(64, 2 * max(x, y) + 2); conditions are exact only inside it.
Both laws are checked on the task's hidden inputs. Rows are written as they finish.
Usage: python3 l3ar33_offline.py <out.jsonl>"""
import json, time, sys
import loop3
import l3s5_axiom as X, l3s6_axiom as Z, l3pre as P, l3bidir as B, l3ar25_domain as D, l3s7_axiom as S7
from l3ar32_offline import invent_targeted, enum_k2

SETS = ["X21", "X22", "eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]


def _u(t):
    return "u" if t == "x" else (tuple([t[0]] + [_u(a) for a in t[1:]]) if isinstance(t, tuple) else t)


def law_fn(t, c):
    t = _u(t)
    return lambda x: X.ev_xr(t, x, c)


def hidden_ok(task, f, seen):
    try:
        hs = [x for x in task._hidden(seen)][:60]
    except Exception:
        return None
    return all(f(x) == task.function(x) for x in hs) if hs else None


def main(out):
    fo = open(out, "w")
    for s in SETS:
        for t in D.tasks_of(s):
            if t.domain != "nat":
                continue
            fit = [(x, y) for x, y in t._fit() if isinstance(x, int) and isinstance(y, int)]
            if len(fit) < 2:
                continue
            loop3.set_dom("nat")
            xs, ys = tuple(x for x, _ in fit), tuple(y for _, y in fit)
            seen = {x for x, _ in t._fit()}
            t0 = time.process_time(); spec, nconst, cmax = enum_k2(xs, ys); te = time.process_time() - t0
            R = max(64, 2 * max(list(xs) + list(ys)) + 2)
            K = P.PreKnowledge("nat", range(0, R))
            b0 = P.STATS["table_cpu"]
            t0 = time.process_time(); res, st = B.constants_for(K, list(xs), list(ys), 3); tb = time.process_time() - t0
            t0 = time.process_time(); tg = invent_targeted(list(xs), set(res)) if res else None; tt = time.process_time() - t0
            e_ok = hidden_ok(t, law_fn(eval(spec["t"]) if isinstance(spec["t"], str) else spec["t"], spec["c_value"]), seen) if spec else None
            g_law = res[tg[1]] if tg else None
            g_ok = hidden_ok(t, law_fn(g_law, tg[1]), seen) if tg else None
            if spec and not tg:
                o = "ENUM only"
            elif tg and not spec:
                o = "BIDIR only"
            elif spec and tg:
                o = "both, same constant" if spec["c_value"] == tg[1] else "both, different constant"
            else:
                o = "neither" + (" (absence within range)" if not res else " (admissible values, no constant term)")
            row = {"set": s, "task": t.name, "gen": t.generation, "outcome": o, "enum_c": spec["c_value"] if spec else None,
                   "bidir_c": tg[1] if tg else None, "enum_hidden_ok": e_ok, "bidir_hidden_ok": g_ok, "R": R,
                   "cpu_enum": round(te, 4), "cpu_bidir": round(tb, 4), "cpu_targeted": round(tt, 4),
                   "cpu_tables": round(P.STATS["table_cpu"] - b0, 4), "states": st["states"], "classes": st["classes"],
                   "capped": st["capped"], "n_admissible": len(res)}
            fo.write(json.dumps(row) + "\n"); fo.flush()
    fo.close()


if __name__ == "__main__":
    main(sys.argv[1])
