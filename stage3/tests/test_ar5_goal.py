"""AR5 E-B: the goal-directed last level gives exactly the matches of the full bottom-up enumeration (same order)."""
import os, sys, random
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
import pytest
import loop3, l3s5_axiom as X, l3s7_axiom as S7
import l3ar_harness as H


def cases():
    out = []
    for which in ("eval1", "probe", "attention", "memory"):
        for t in H.public_tasks(which):
            if t.form == "regular":
                out.append((which, t.name))
    return out


@pytest.mark.parametrize("which,name", cases())
def test_goal_equals_bottom_up(which, name):
    t = [t for t in H.public_tasks(which) if t.name == name][0]
    loop3.set_dom(t.domain); X.COMPOSE = True
    fit = t._fit(); xs = [x for x, _ in fit]; ys = tuple(y for _, y in fit)
    P = tuple(xs + H.std_pool(t.domain, fit)[:8])
    for k, cap in ((3, 150000), (4, 150000), (4, 3000)):
        full = list(X._matching(X._enum_compose([("x", P)], None, k, cap), ys, len(ys)))
        goal = list(X._enum_goal([("x", P)], k, cap, ys, len(ys)))
        assert full == goal
    # concept leaves (kind xr): a random concept vector
    r = random.Random(name)
    zs = tuple(r.choice([None] + list(range(5))) if t.domain == "nat" else (ys[i % len(ys)]) for i in range(len(P)))
    full = list(X._matching(X._enum_compose([("u", P), ("r", zs)], None, 3, 60000), ys, len(ys)))
    goal = list(X._enum_goal([("u", P), ("r", zs)], 3, 60000, ys, len(ys)))
    assert full == goal
