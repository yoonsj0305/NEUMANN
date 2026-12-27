"""AR15 fix candidate: revisions propagate through the whole dependency closure (any depth), dependents are kept only if
they reproduce their own evidence, dependents of invalidated laws are invalidated, unrelated laws are untouched, and laws
depending on a HYPOTHESIS memory are labelled. Own constructions (not the Codex audit data)."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
import loop3, l3s7_axiom as S7, l3ar_axiom as AR

loop3.set_dom("nat")
LOW = {"form": "L2", "t": "('dbl', 'x')", "size": 1}                       # stored law, wrong beyond its evidence
REV = {"form": "L2", "t": "('max', ('dbl', 'x'), ('sq', 'x'))", "size": 3}  # revision: equals dbl on 0..2 only


def lc(op_id, op_spec, outer="inc"):
    n = "lib:lib:" + op_id
    return {"form": "LC", "t": repr((outer, (n, "x"))), "size": 2, "ops": {n: op_spec}}


def ev(spec, xs):
    p = S7.predictor(spec)
    return [[x, p(x)] for x in xs]


def chain(depth, xs_ok):
    """lower <- d1 <- d2 <- ... (each embeds the previous by value); evidence on xs_ok"""
    lib = [{"id": "low", "spec": LOW, "unit": {"evidence_points": ev(LOW, [0, 1, 2])}}]
    prev_id, prev = "low", LOW
    for d in range(1, depth + 1):
        sp = lc(prev_id, prev)
        lib.append({"id": f"d{d}", "spec": sp, "unit": {"evidence_points": ev(sp, xs_ok)}})
        prev_id, prev = f"d{d}", sp
    lib.append({"id": "low.rev", "spec": REV, "unit": {"revises": "lib:low", "revision_kind": "error", "evidence_points": ev(REV, [0, 1, 2, 5])}})
    lib.append({"id": "other", "spec": {"form": "L2", "t": "('inc', 'x')", "size": 1}, "unit": {"evidence_points": [[3, 4]]}})
    return lib


def run(lib):
    AR.RIPPLE_RECURSIVE = True
    try:
        return AR.ingest(lib)
    finally:
        AR.RIPPLE_RECURSIVE = False


def test_deep_chain_relinked():
    for depth in (1, 2, 3, 4):
        # evidence where inc^k(x) stays in 0..2 for the inner dbl input: x = 0 keeps inner values small at every level
        lib = chain(depth, [0])
        out, log = run(lib)
        ids = {e["id"]: e for e in out}
        assert "low" not in ids and "other" in ids
        for d in range(1, depth + 1):
            assert [l for l in log if l[1] == f"d{d}"][0][0] == "relinked", (depth, d, log)
            assert "low" not in AR.refs(ids[f"d{d}"]["spec"]) and "low.rev" in AR.refs(ids[f"d{d}"]["spec"])
        top = S7.predictor(ids[f"d{depth}"]["spec"])
        assert top(7) == 49 + depth                  # d_k(x) = law(x) + k with the revised law (max(2x, x^2)); old: 14 + k


def test_invalid_branch_and_dependents():
    lib = chain(3, [6])                                  # evidence at 6: dbl and the revision differ -> d1 cannot be rebuilt
    out, log = run(lib)
    kinds = {l[1]: l[0] for l in log if l[1] in ("d1", "d2", "d3")}
    assert kinds == {"d1": "invalidated", "d2": "invalidated", "d3": "invalidated"}, log
    assert {e["id"] for e in out} == {"low.rev", "other"}


def test_single_level_same_as_direct_ingest():
    lib = chain(1, [0, 1])
    a, la = AR.ingest(lib)
    b, lb = run(lib)
    assert [e["id"] for e in a] == [e["id"] for e in b]
    assert [e["spec"] for e in a] == [e["spec"] for e in b]


def test_hypothesis_dependency_label():
    h = {"form": "L2", "t": "('sq', 'x')", "size": 1}
    dep = lc("h", h)
    lib = [{"id": "h", "spec": h, "unit": {"epistemic": "HYPOTHESIS", "evidence_points": [[2, 4]]}},
           {"id": "dep", "spec": dep, "unit": {"evidence_points": ev(dep, [1, 2])}},
           {"id": "dep2", "spec": lc("dep", dep), "unit": {"evidence_points": ev(lc("dep", dep), [1])}}]
    out, log = run(lib)
    lab = {e["id"]: (e.get("unit") or {}).get("hypothesis_dependent") for e in out}
    assert lab["dep"] == ["h"] and lab["dep2"] and "h" in lab["dep2"]
