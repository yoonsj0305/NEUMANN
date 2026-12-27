"""AR7 P0 (property): the returned law reproduces every valid observation of the task (fit and every answered query,
whoever asked it), for the AR7 candidate options. Labels that are undefined or outside the executor's range are not
evidence. Runs the harness session on every public regular task and the E1/E2 dev lineages' first generation."""
import os, sys, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
import pytest
import l3ar_harness as H, loop3, l3s7_axiom as S7, l3s15_axiom as C15

ARM = os.environ.get("AR7_ARM", "I7E")


def cases():
    out = []
    for which in ("eval1", "probe", "attention", "memory"):
        out += [(which, t.name) for t in H.public_tasks(which) if t.form == "regular"]
    return out


@pytest.mark.parametrize("which,name", cases())
def test_returned_law_reproduces_all_evidence(which, name):
    t = [t for t in H.public_tasks(which) if t.name == name][0]
    fit, tid, rep, trace, cpu = H.run_session(t, ARM, [], 16)
    rec = rep["records"][tid]
    sp = rec.get("spec")
    if not sp:
        return
    loop3.set_dom(t.domain)
    p = S7.predictor(S7._norm(sp))
    for x, y in list(fit) + list(trace):
        if y is None or C15._big(y):
            continue
        try:
            v = p(x)
        except Exception:
            v = "EXC"
        assert v == y, (name, x, y, v)
