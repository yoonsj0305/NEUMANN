"""AR9 A-H1 (exactness): the 3-point screen never rejects a constant for which the full K enumeration has a candidate, and
fit_K returns the same law with and without the screen (public regular tasks, invented constants of their fit data)."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
import pytest
import l3ar_harness as H, loop3, l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7


class Obs:
    def __init__(self, fit):
        self.fit = list(fit); self.all = list(fit); self.known = dict(fit)


def cases():
    out = []
    for which in ("eval1", "probe", "attention", "memory"):
        out += [(which, t.name) for t in H.public_tasks(which) if t.form == "regular"]
    return out


@pytest.mark.parametrize("which,name", cases())
def test_screen_exact(which, name):
    t = [t for t in H.public_tasks(which) if t.name == name][0]
    loop3.set_dom(t.domain)
    X.STREAMS = X.LISTS = None; X.GUARD_LAZY = True
    fit = t._fit(); xs = [x for x, _ in fit]; ys = tuple(y for _, y in fit)
    consts, _ = Z.invent_constants(xs, 0)
    for t_c, val, size in consts:
        if not Z._k_possible(xs, ys, val, 3, True):
            assert next(iter(Z._k_specs(xs, ys, t_c, val, size, False)), None) is None, (name, val)
    o = Obs(fit)
    for bound in (None, S7.TAG + 12 * S7.tbits("x")):
        Z.K_BOUND = bound
        Z.K_SCREEN = False
        a = Z.fit_K(o, consts, False)
        Z.K_SCREEN = True
        b = Z.fit_K(o, consts, False)
        Z.K_SCREEN = False
        assert a == b, (name, bound)
    Z.K_BOUND = None
