"""SR16 pre-contract census: where does one session's computation go, and how much of it recomputes a value the session
already computed? Runs the dev worker's session in-process (mode from argv) with counters around the evaluation
primitives. Key of an evaluation = (term, bindings); a repeat is a call whose key was seen before in the session.
Stage tags: select (K12.classify), search (stage1 minus select), late (C2/K stages), critique (C15/C14), unit.
Usage: python3 l3s16_census.py MODE DOM SEED"""
import json, sys, time
from collections import defaultdict
MODE, DOM, SEED = sys.argv[1:4]
ARGS = list(sys.argv)
import loop2, loop3, loop3_suite as S, l3s7_axiom as S7, l3w_host as H
loop3.set_dom(DOM)
fams = [f for d, f in S7.PAIRS if d == DOM]
refs, tasks = {}, []
for fam in fams:
    tid = H.opaque(DOM, fam, SEED); ref = S.FAMILIES[DOM][fam]; refs[tid] = ref
    task = S.make_task(loop2.DOM, ref, f"{SEED}:{fam}")
    tasks.append({"id": tid, "fit": [[H.enc(x), H.enc(y)] for p in ("train", "test", "valid") for x, y in task[p]]})
sys.argv = ["l3w_worker.py", MODE]
import l3w_worker as W
import l3s5_axiom as X, l3s4_axiom as A, l3s12_axiom as K12, l3s14_axiom as C14, l3s15_axiom as C15, l3_learn as L

STAGE = ["search"]
X.COMPOSE = len(ARGS) > 5 and ARGS[5] == "compose"
calls, seen, rep, cpu = defaultdict(int), {}, defaultdict(int), defaultdict(float)
cross, sampled = defaultdict(int), defaultdict(int)
SAMPLE = int(ARGS[4]) if len(ARGS) > 4 else 1        # hash-sampled repeat estimate (1 = exact)


def count(kind, key):
    st = STAGE[-1]
    calls[(st, kind)] += 1
    h = hash(key)
    if h % SAMPLE:
        return
    sampled[(st, kind)] += 1
    if h in seen:
        rep[(st, kind)] += 1
        cross[(seen[h], st)] += 1
    else:
        seen[h] = st


o_x, o_xr, o_lm, o_ev2 = X.ev_x, X.ev_xr, A.least_model, L.ev2
X.ev_x = lambda t, x: (count("ev_x", ("x", t, x)), o_x(t, x))[1]
X.ev_xr = lambda t, x, r: (count("ev_xr", ("xr", t, x, r)), o_xr(t, x, r))[1]


def lm(lows, x, cap=200):
    count("lfp", ("lfp", tuple(lows), x)); return o_lm(lows, x, cap)
A.least_model = lm


def tag(mod, name, st):
    f = getattr(mod, name)
    def g(*a, **k):
        STAGE.append(st); t0 = time.process_time()
        try:
            return f(*a, **k)
        finally:
            cpu[st] += time.process_time() - t0; STAGE.pop()
    return g


K12.classify = tag(K12, "classify", "select")
C15.critique = tag(C15, "critique", "critique")
C14.critique = tag(C14, "critique", "critique")
W.fit_c2_goal = tag(W, "fit_c2_goal", "late")
W.Z.fit_K = tag(W.Z, "fit_K", "late")
ask = lambda tid, v: (lambda r: r)(_ask(tid, v))


def _ask(tid, v):
    try:
        return refs[tid](v)
    except Exception:
        return None


opcalls, opseen, oprep, opsampled = defaultdict(int), set(), defaultdict(int), defaultdict(int)


def wrap_op(name, f):
    def g(*a):
        st = STAGE[-1]; opcalls[st] += 1
        h = hash((name, a))
        if h % SAMPLE:
            return f(*a)
        opsampled[st] += 1
        if h in opseen:
            oprep[st] += 1
        else:
            opseen.add(h)
        return f(*a)
    return g


for tab in (loop2.UNARY, loop2.BINARY):
    for k in list(tab):
        tab[k] = wrap_op(k, tab[k])
t0 = time.process_time()
res, lib, inv = W.session(DOM, tasks, [], ask)
total = time.process_time() - t0
out = {"mode": MODE, "dom": DOM, "seed": SEED, "total_cpu": round(total, 2),
       "stage_cpu": {k: round(v, 2) for k, v in cpu.items()},
       "calls": {f"{s}/{k}": n for (s, k), n in calls.items()}, "sampled": {f"{s}/{k}": n for (s, k), n in sampled.items()}, "repeats": {f"{s}/{k}": n for (s, k), n in rep.items()},
       "cross_first_seen_then_reused": {f"{a}->{b}": n for (a, b), n in cross.items()},
       "all_calls": sum(calls.values()), "all_sampled": sum(sampled.values()), "all_repeats": sum(rep.values()), "unique": len(seen),
       "solved": sum(1 for r in res.values() if r["spec"]),
       "op_applications": dict(opcalls), "op_sampled": dict(opsampled), "op_repeats_in_sample": dict(oprep),
       "op_repeat_rate": {k: round(oprep.get(k, 0) / v, 4) for k, v in opsampled.items()}, "op_sample": SAMPLE}
out["compose"] = X.COMPOSE
json.dump(out, open(f"results/L3/sr16/census_{MODE}_{DOM}_{SEED}{'_compose' if X.COMPOSE else ''}.json", "w"), indent=1)
print(json.dumps(out, indent=1))
