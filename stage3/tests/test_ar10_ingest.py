"""AR10 C (revision ripple): when an error revision supersedes an acquired law, laws that use it as an operation (LC) are
relinked to the revised law and kept only if they still reproduce their own evidence; otherwise invalidated."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
import loop3, l3s7_axiom as S7, l3ar_axiom as AR


def test_lc_dependents_relinked_or_invalidated():
    loop3.set_dom("nat")
    G = {"form": "L2", "t": "('dbl', 'x')", "size": 1}                 # stored (wrong beyond its evidence)
    R = {"form": "L2", "t": "('add', 'x', 'x')", "size": 1}            # the revision: same values -> dependents survive
    R2 = {"form": "L2", "t": "('sq', 'x')", "size": 1}                 # a revision with other values -> dependents fail
    op = "lib:lib:g"
    lc = {"form": "LC", "t": repr(("inc", (op, "x"))), "size": 2, "ops": {op: G}}
    p = S7.predictor(lc)
    ev = [[x, p(x)] for x in (3, 5, 7)]
    for rev, expect in ((R, "relinked"), (R2, "invalidated")):
        lib = [{"id": "g", "spec": G}, {"id": "r", "spec": rev, "unit": {"revises": "lib:g", "revision_kind": "error"}},
               {"id": "d", "spec": lc, "unit": {"evidence_points": ev}}]
        out, log = AR.ingest(lib)
        assert [l[0] for l in log if l[1] == "d"] == [expect], log
        if expect == "relinked":
            d = [e for e in out if e["id"] == "d"][0]["spec"]
            assert "lib:lib:r" in d["ops"] and "lib:lib:g" not in d["ops"]
            assert all(S7.predictor(d)(x) == y for x, y in ev)
        else:
            assert not [e for e in out if e["id"] == "d"]
