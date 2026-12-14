"""AR8 D (exactness): the lazy guard construction yields the same conditional laws in the same order as the guard table
enumeration, on the fit data of every public regular task (x leaves) and with an invented constant leaf (K4 shape)."""
import itertools, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
import pytest
import l3ar_harness as H, loop3, l3s5_axiom as X


def cases():
    out = []
    for which in ("eval1", "probe", "attention", "memory"):
        out += [(which, t.name) for t in H.public_tasks(which) if t.form == "regular"]
    return out


def both(leaves, ev, ys, n=301):
    X.GUARD_LAZY = False
    a = list(itertools.islice(X.guarded(leaves, ev, list(ys)), n))
    X.GUARD_LAZY = True
    b = list(itertools.islice(X.guarded(leaves, ev, list(ys)), n))
    X.GUARD_LAZY = False
    return a, b


@pytest.mark.parametrize("which,name", cases())
def test_lazy_guards_identical(which, name):
    t = [t for t in H.public_tasks(which) if t.name == name][0]
    loop3.set_dom(t.domain)
    X.STREAMS = X.LISTS = None
    fit = t._fit()
    xs = [x for x, _ in fit]; ys = tuple(y for _, y in fit)
    a, b = both([("x", tuple(xs))], lambda u, i: X.ev_x(u, xs[i]), ys)
    assert a == b
    if t.domain == "nat":                                  # K4 shape: constant leaf r = 1
        c = tuple(1 for _ in xs)
        a, b = both([("u", tuple(xs)), ("r", c)], lambda u, i: X.ev_xr(u, xs[i], c[i]), ys)
        assert a == b
