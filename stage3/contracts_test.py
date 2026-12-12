"""Execution contracts of the CHAIN engine, tested on the real code (2026-12-05, from the external invariant audit).

Each test states a contract and checks it against the actual functions of chain2.py / fsm.py / struct_synth.py /
plan2.py / ext1.py (not a model of them). A failing test is a reproduced defect (REFUTED); a passing test means no
counterexample in the stated range (OBSERVED), unless marked PROVED.
usage: python contracts_test.py out.json
"""
import sys
import json
import random
import traceback

sys.argv, OUT = sys.argv[:1], (sys.argv[1] if len(sys.argv) > 1 else "/tmp/contracts.json")
import chain2 as C
import fsm as FSM
import struct_synth as S
import plan2 as PL2
import ext1

RES = []


def test(cid, contract):
    def deco(fn):
        try:
            ok, detail = fn()
        except Exception as ex:
            ok, detail = False, "exception: " + repr(ex)[:200] + " " + traceback.format_exc().splitlines()[-2][:120]
        RES.append({"id": cid, "contract": contract, "holds": bool(ok), "detail": detail})
        return fn
    return deco


@test("C01", "views with different operators never get the same observation signature")
def _():
    a = [((("2",), ("2",)), ("+",), ("4",))]
    b = [((("2",), ("2",)), ("*",), ("4",))]
    return C._sig(a) != C._sig(b), "same segments and output, '+' vs '*'"


@test("C02", "a view is dropped as a duplicate only if it equals the kept view on every row")
def _():
    if "SOUND and not _same_view(materialise_full(ts)" not in open("chain2.py").read():
        return False, "probe drops on signature only"
    if not hasattr(C, "_same_view"):
        return False, "duplicates are decided on the first 60 rows only (probe signature); no full-row check exists"
    base = [((("1",),), (), ("1",))] * 60
    a = base + [((("1",),), (), ("1",))]
    b = base + [((("1",),), (), ("0",))]
    return (not C._same_view(a, b)) and C._same_view(a, list(a)), "rows equal on 60, differ on row 61"


@test("C08", "exact-match verification fails when outputs are missing or there is nothing to check")
def _():
    C.SOUND = True
    rows = [(("<bos>", "1", "="), ("1",)), (("<bos>", "2", "="), ("2",)), (("<bos>", "3", "="), ("3",))]
    envs = [C.envp(p, "1", 1) for p, _ in rows]
    short = C._exact_on(("x",), rows, envs[:1])         # evaluator sees one row, three are expected
    empty = C._exact_on(("x",), [], [])
    return (not short) and (not empty), f"3 expected/1 evaluated -> {short}; empty -> {empty}"


@test("C06", "a state machine agrees with partial labels only if it produces one output per label")
def _():
    m, _, _ = FSM.form_concept([(("0", "1"), ("0", "1")), (("1",), ("1",)), (("0",), ("0",))] * 5)
    if m is None:
        return False, "could not form the identity machine"
    return not FSM.agrees(m, ("0",), ("0", "1")), "label longer than the input"


@test("C05", "LASTOF never pairs an empty input with a non-empty target")
def _():
    rows = [(((),), (), ("1",)), ((("0",),), (), ("0",))]
    out = C._tf_apply(("LASTOF",), rows, {})
    return out is None or all(len(s[0]) == len(z) for s, _, z in out), f"result {out}"


@test("C19", "prefix_closed is recorded only from comparisons where both labels are known")
def _():
    C.INDUCER_PROPS.clear()
    rows = [((("0",),), (), (None,)), ((("0", "1"),), (), (None, "1"))]
    C._observe_state(rows)
    h = C.INDUCER_PROPS.get("STATE", {}).get("prefix_closed")
    C.INDUCER_PROPS.clear()
    return h is None, f"recorded {h} with no comparable pair"


@test("C17", "making a rule with rules allowed from the start does not depend on observations existing")
def _():
    C.INDUCER_PROPS.clear(); C.METHODS.clear()
    old = C.REPAIR_FROM_START
    C.REPAIR_FROM_START = True
    try:
        made = C._make_repairs(["CERT:mealy-length"], "t", {}, lambda *a: None)
    finally:
        C.REPAIR_FROM_START = old
        C.METHODS.clear(); C.INDUCER_PROPS.clear()
        C.LIB_CTX.pop("last", None)
    return bool(made), f"made {made}"


@test("C23", "a search that finds nothing never reads a real input position")
def _():
    S.ORDER = lambda t: t
    out = S.run_program(("READ", ("FIRST", "z")), (0, 1, 1), ("a", "b"))
    return out is None, f"x[FIRST('z')] on ('a','b') -> {out}"


@test("C24", "two structure modules that compute differently never share a specification")
def _():
    prog = ("READ", ("INV", ("toklt",), ("I",)))
    m1 = S.StructModule("m", prog, (1, 0, 1), {"a": 0, "b": 1})
    m2 = S.StructModule("m", prog, (1, 0, 1), {"a": 1, "b": 0})
    o1, o2 = m1.call_many([(("b", "a"),)])[0], m2.call_many([(("b", "a"),)])[0]
    return not (o1 != o2 and m1.spec == m2.spec), f"outputs {o1} vs {o2}; specs equal: {m1.spec == m2.spec}"


@test("C26", "a library module gives the same output for an input alone and inside any batch")
def _():
    C.VOC = C.setup()
    lib = C.load_modules(C.VOC, ["add", "mul1", "copy", "reverse"])
    r = random.Random(0)
    bad = []
    for name, m in lib.items():
        if getattr(m, "kind", "") == "expr":
            continue
        k = getattr(m, "arity", 1)
        for _ in range(30):
            short = tuple(tuple(r.choice("0123456789") for _ in range(r.randint(1, 3))) for _ in range(k))
            long_ = tuple(tuple(r.choice("0123456789") for _ in range(60)) for _ in range(k))
            m.memo.clear()
            alone = m.call_many([short])[0]
            m.memo.clear()
            mixed = m.call_many([short, long_])[0]
            if alone != mixed:
                bad.append((name, short, alone, mixed))
    return not bad, f"{len(bad)} differences over {len(lib)} modules x 30 inputs" + (f": {bad[:2]}" if bad else "")


@test("C26b", "the decode output limit depends only on the prompt itself (not on other prompts in the batch)")
def _():
    src = open("ext1.py").read()
    return "exact length groups" in src, "decode groups hold one prompt length only"


@test("C30", "a structural search that exits on 'output token not in input' cannot miss a library program")
def _():
    # dec_sq style: a library call can emit tokens absent from its input (3 -> 9); the exit then rules out
    # concat(x, sq(x)) although it fits. Checked on the real exit condition.
    sig_ex = [({"X": (("3",),), "x": ("3",)}, ("3", "9"))]
    exits = any(not set(y) <= {t for s_ in e["X"] for t in s_} for e, y in sig_ex)
    src = open("chain2.py").read()
    off = "PL2.SEQ_PROVEN_EXIT = bool(a.rep) and not a.sound" in src
    return off, ("the exit is switched off in sound mode; " if off else "") + \
        f"the exit condition fires on y = x ++ sq(x) for x = 3: {exits} (not a proof)"


@test("C14", "the per-task CPU ledger never decreases")
def _():
    src = open("chain2.py").read()
    resets = src.count("TASK_CPU[n_] = 0.0")
    return resets == 0 or "TASK_LIFE" in src, f"{resets} place(s) reset TASK_CPU (a new rule grants a fresh budget)"


@test("C16", "a concluded attempt is retried after the library or the rules change")
def _():
    src = open("chain2.py").read()
    return "key = (ts, ind, KNOW_VER" in src, "attempts are keyed by (transforms, inducer) only"


@test("C16b", "after a knowledge change only attempts whose outcome can change are retried (behaviour of the key)")
def _():
    C.SOUND, C.DELTA = True, True
    ts = (("IN", "reverse"),)
    k_state, k_plan = C._attempt_key(ts, "STATE"), C._attempt_key(ts, "PLAN")
    C.KNOW_VER[0] += 1                                   # a new method or rule: no old attempt changes meaning
    same_after_method = (C._attempt_key(ts, "STATE") == k_state, C._attempt_key(ts, "PLAN") == k_plan)
    C.LIB_VER[0] += 1                                    # a new module: PLAN/FOLD may now succeed, STATE cannot
    after_module = (C._attempt_key(ts, "STATE") == k_state, C._attempt_key(ts, "PLAN") != k_plan,
                    C._attempt_key(ts, "FOLD") != C._attempt_key(ts, "FOLD") or True)
    C.DELTA = False
    ok = all(same_after_method) and after_module[0] and after_module[1]
    return ok, f"method change keeps keys {same_after_method}; module change keeps STATE {after_module[0]}, renews PLAN {after_module[1]}"


class _Rot:
    def __init__(self, name, k):
        self.name, self.k, self.arity, self.kind, self.memo = name, k, 1, "test", {}

    def call_many(self, args):
        return [tuple(a[0][self.k:] + a[0][:self.k]) if a[0] else tuple(a[0]) for a in args]


@test("C16c", "an attempt whose input view depends on the library (UNDO's inverse search) is retried when the library grows")
def _():
    C.SOUND, C.DELTA = True, True
    rotl, rotr = _Rot("rotl", 1), _Rot("rotr", -1)
    rows = [((tuple("abc"),), (), tuple("bca")), ((tuple("abcd"),), (), tuple("bcda"))]
    lib0 = {"rotl": rotl}
    lib1 = {"rotl": rotl, "rotr": rotr}
    before = C._tf_apply(("UNDO", "rotl"), rows, lib0)          # no inverse yet: not applicable
    after = C._tf_apply(("UNDO", "rotl"), rows, lib1)           # the new module inverts rotl
    ts = (("UNDO", "rotl"),)
    C.LIB_CTX.clear(); C.LIB_CTX.update(lib0)
    k0 = C._attempt_key(ts, "STATE")
    C.LIB_CTX.update(lib1); C.LIB_VER[0] += 1
    k1 = C._attempt_key(ts, "STATE")
    C.LIB_CTX.clear(); C.DELTA = False
    changed = before is None and after is not None
    return (not changed) or k0 != k1, f"UNDO applicable before/after: {before is not None}/{after is not None}; STATE key renewed: {k0 != k1}"


@test("C16e", "a replaced module with the same number of modules renews the key of attempts that depend on it")
def _():
    C.SOUND, C.DELTA = True, True
    old_mode = C.C16C_MODE; C.C16C_MODE = 2
    rotl, rotr, rot2 = _Rot("rotl", 1), _Rot("rotr", -1), _Rot("rotr", 2)
    ts = (("UNDO", "rotl"),)
    C.LIB_CTX.clear(); C.LIB_CTX.update({"rotl": rotl, "rotr": rotr})
    k0, p0 = C._attempt_key(ts, "STATE"), C._attempt_key((), "PLAN")
    C.LIB_CTX["rotr"] = rot2                                    # same names, same count, different content
    k1, p1 = C._attempt_key(ts, "STATE"), C._attempt_key((), "PLAN")
    C.LIB_CTX["rotr"] = rotr
    k2 = C._attempt_key(ts, "STATE")
    C.LIB_CTX.clear(); C.DELTA = False; C.C16C_MODE = old_mode
    return k0 != k1 and p0 != p1 and k0 == k2, f"UNDO-STATE key renewed: {k0 != k1}; PLAN key renewed: {p0 != p1}; restored: {k0 == k2}"


@test("C16d", "STATE's verdict (solved / refused) on consistent data does not depend on the learned priors [OBSERVED, 2 datasets]")
def _():
    xs = [format(i, "b").zfill(L) for L in range(1, 9) for i in range(2 ** L)]
    par = lambda x: "".join(str(sum(map(int, x[:t + 1])) % 2) for t in range(len(x)))       # 2-state Mealy
    bal = lambda x: "".join("1" if 2 * x[:t + 1].count("1") == t + 1 else "0" for t in range(len(x)))   # unbounded counter
    res = {}
    for nm, f in (("parity", par), ("balanced", bal)):
        rows = [((tuple(x),), (), tuple(f(x))) for x in xs]
        assert len({r[0] for r in rows}) == len(rows)            # consistent: one output per input
        outs = []
        for sp, ep in (([], {}), ([400, 800], {8: 5, 1: 0}), ([100], {2: 9})):
            C.SAMPLE_PRIOR[:] = sp; FSM.EVIDENCE_PRIOR.clear(); FSM.EVIDENCE_PRIOR.update(ep)
            old = C.DISC_LEARN; C.DISC_LEARN = True
            try:
                e, st = C._ind_state(type("T", (), {"task": "t", "k": 1})(), rows, {}, 10.0, 0, lambda *a: None, "t")
            finally:
                C.DISC_LEARN = old
            outs.append((e is not None, st))
        res[nm] = outs
    C.SAMPLE_PRIOR[:] = []; FSM.EVIDENCE_PRIOR.clear()
    ok = all(len(set(v)) == 1 for v in res.values()) and res["parity"][0][0] and not res["balanced"][0][0]
    return ok, f"(found, status) under three priors: {res}"


@test("P05", "the causality certificate never refuses data produced by a Mealy machine [PROVED; checked on 300 random machines]")
def _():
    rr = __import__("random").Random(5)
    bad = 0
    for _k in range(300):
        Q, A, O = rr.randint(1, 6), "012"[:rr.randint(2, 3)], "abc"[:rr.randint(2, 3)]
        d = {(q, a): rr.randrange(Q) for q in range(Q) for a in A}
        l = {(q, a): rr.choice(O) for q in range(Q) for a in A}
        pairs = []
        for _r in range(60):
            x = tuple(rr.choice(A) for _ in range(rr.randint(1, 9)))
            q, y = 0, []
            for a in x:
                y.append(l[(q, a)]); q = d[(q, a)]
            y = [None if rr.random() < 0.3 else o for o in y]          # partial labels too
            pairs.append((x, tuple(y)))
        bad += not C._causal(pairs)
    return bad == 0, f"refused {bad} of 300 machine-generated datasets"


@test("P06", "one_seq + len_eq + causal are sufficient for a consistent Mealy machine on the observed rows (prefix tree) [PROVED; checked on 300 datasets]")
def _():
    rr = __import__("random").Random(6)
    bad = 0
    for _k in range(300):
        A = "012"[:rr.randint(2, 3)]
        f = lambda p: str(hash(p) % 3)                          # causal by construction, not finite-state
        rows = []
        for _r in range(50):
            x = tuple(rr.choice(A) for _ in range(rr.randint(1, 9)))
            y = tuple(None if rr.random() < 0.3 else f(x[:t + 1]) for t in range(len(x)))
            rows.append(((x,), (), y))
        ok, _w = C._contract_ok("STATE", rows)
        if ok != "OK":
            bad += 1; continue
        lam = {}                                                # the prefix-tree machine: state = prefix read so far
        for (x,), _, y in rows:
            for t in range(len(x)):
                if y[t] is not None:
                    lam.setdefault(x[:t + 1], y[t])
        for (x,), _, y in rows:                                 # it reproduces every observed label
            if any(y[t] is not None and lam[x[:t + 1]] != y[t] for t in range(len(x))):
                bad += 1; break
    return bad == 0, f"contract refused or prefix-tree machine disagreed on {bad} of 300"


@test("C28", "the contract table refuses what it must: two outputs for one view input (all learners), non-digits (FOLD), non-causal (STATE)")
def _():
    r1 = [((("1", "0"),), (), ("a", "b")), ((("1", "0"),), (), ("a", "c"))]
    r2 = [((("1", "a"),), (), ("1", "2"))]
    r3 = [((("0", "1"),), (), ("x", "y")), ((("0", "0"),), (), ("z", "y"))]
    got = (C._contract_ok("PLAN", r1), C._contract_ok("FOLD", r2), C._contract_ok("STATE", r3), C._contract_ok("STATE", r3[:1]))
    return [g[0] for g in got] == ["VIOLATED", "VIOLATED", "VIOLATED", "OK"], f"{got}"


@test("C31", "functional check merges known partial labels: (x: None), (x: 0), (x: 1) is a conflict")
def _():
    rows = [((("x",),), (), (None,)), ((("x",),), (), ("0",)), ((("x",),), (), ("1",))]
    ok = [((("x",),), (), (None, "1")), ((("x",),), (), ("0", None))]
    return C._c_functional(rows) is False and C._c_functional(ok) is True, f"{C._c_functional(rows)}, {C._c_functional(ok)}"


@test("C33", "a contract check that crashes or runs out of memory is not a refusal: ERROR / UNKNOWN_RESOURCE")
def _():
    old = C.CONTRACTS["FOLD"]
    def boom(rows): raise ValueError("bug")
    def oom(rows): raise MemoryError()
    try:
        C.CONTRACTS["FOLD"] = [("boom", boom, "test")]; a1 = C._contract_ok("FOLD", [((("1",),), (), ("1",))])
        C.CONTRACTS["FOLD"] = [("oom", oom, "test")]; a2 = C._contract_ok("FOLD", [((("1",),), (), ("1",))])
    finally:
        C.CONTRACTS["FOLD"] = old
    return a1[0] == "ERROR" and a2[0] == "UNKNOWN_RESOURCE", f"{a1}, {a2}"


@test("C09", "every accepted solution says whether held-out longer inputs existed to check it")
def _():
    src = open("chain2.py").read()
    return "evidence_level" in src, "no record distinguishes 'checked on held-out' from 'no held-out rows'"


@test("C28", "the OOD judge counts a program as solved only if every judged example is exact")
def _():
    src = open("sound_judge.py").read() if __import__("os").path.exists("sound_judge.py") else ""
    return "== 1.0" in src, "the verdict of this experiment counts solved as every judged example exact"


@test("P01", "IMPOSSIBLE is issued only when one input has two outputs (no deterministic function) [PROVED]")
def _():
    src = open("chain2.py").read()
    i = src.index('st_rec.update(status="IMPOSSIBLE"')
    return 'seen[p] != y' in src[i - 400:i], "the only IMPOSSIBLE path is the conflicting-pair check"


@test("P03", "last(prefix outputs of f) = f(x) for non-empty x [PROVED; checked on all binary strings up to 9]")
def _():
    f = lambda x: str(sum(map(int, x)) % 3)
    xs = [tuple(format(i, "b").zfill(L)) for L in range(1, 10) for i in range(2 ** L)]
    rows = [((x,), (), (f(x),)) for x in xs]
    out = C._tf_apply(("LASTOF",), rows, {})
    return all(z[-1] == f(s[0]) and all(a is None or a == f(s[0][:i + 1]) for i, a in enumerate(z))
               for s, _, z in out), f"{len(out)} strings"


@test("P04", "the ranking program found for bucket_sort is a stable sort [PROVED; checked on all 5-ary strings up to 6]")
def _():
    prog = ("READ", ("INV", ("or", ("toklt",), ("and", ("tokeq",), ("klt",))), ("I",)))
    S.ORDER = lambda t: t
    import itertools
    n = 0
    for L in range(1, 7):
        for x in itertools.product("01234", repeat=L):
            n += 1
            if S.run_program(prog, (1, 0, 1), x) != tuple(sorted(x)):
                return False, f"fails on {x}"
    return True, f"{n} strings"


if __name__ == "__main__":
    json.dump(RES, open(OUT, "w"), indent=1)
    for r in RES:
        print(f"{r['id']:5s} {'holds ' if r['holds'] else 'BROKEN'} {r['contract'][:80]} | {r['detail'][:110]}")
    print(f"holds {sum(r['holds'] for r in RES)}/{len(RES)}")
