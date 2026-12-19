"""AR23 P0-A: enumeration-free structural construction (contract results/L3/L3_AR23_CONTRACT.md).

A value is the combination of its atomic facts; a homomorphism F(g(a,b)) = c(F a, F b) is the c-fold of the images of
x's own facts, so no universe is enumerated (cost ~ size of x). The image of a fact is abstracted into a template over
the fact's coordinates (variables) and the other context elements (wildcard), giving a size-independent law; the size
generalisation is tested by predictions at larger sizes before adoption.

Human-provided (stated): per-domain fact views (value <-> atomic facts, a few lines each), the template abstraction rule,
the schema language. Shared code: fact classes (label + coordinate equality pattern), template learning, folding
(doubling for repeated identical images under an associative, commutative combiner), checks."""
import random, time
import loop2, loop3


def ap(f, *a):
    try:
        return f(*a)
    except Exception:
        return None


# ------------------------------------------------------------------ fact views (data representation, per domain)
def _rel_facts(x):
    n, m = x
    return [(None, (k // n, k % n)) for k in range(n * n) if m >> k & 1]


VIEWS = {
    "rel": {"facts": _rel_facts, "context": lambda x: x[0], "elements": lambda n: range(n),
            "single": lambda lab, co, n: (n, 1 << (co[0] * n + co[1])), "ordered": False,
            "image_facts": _rel_facts, "build": lambda n, fs: (n, sum(1 << (i * n + j) for i, j in set(fs))),
            "combine": "union", "rep_context": 3, "check_inputs": lambda r: [(n, r.getrandbits(n * n)) for n in (5, 6)]},
    "list": {"facts": lambda x: [(a, ()) for a in x], "context": lambda x: None, "elements": None,
             "single": lambda lab, co, n: (lab,), "ordered": True, "image_facts": None, "build": None,
             "combine": "cat", "rep_context": None,
             "check_inputs": lambda r: [tuple(r.choice((0, 1, 2, 3)) for _ in range(L)) for L in (20, 30)]},
    "nat": {"facts": lambda x: [(None, ())] * x if x < 64 else None, "count": lambda x: x, "context": lambda x: None,
            "elements": None, "single": lambda lab, co, n: 1, "ordered": False, "image_facts": None, "build": None,
            "combine": "add", "rep_context": None, "check_inputs": lambda r: [r.randrange(10 ** 4, 10 ** 5) for _ in range(2)]},
}


def fact_class(lab, co):
    """label + equality pattern of the coordinates (e.g. (i, i) vs (i, j)): the symmetry class of a fact"""
    pat = tuple(co.index(c) for c in co)
    return (lab, pat)


# ------------------------------------------------------------------ templates
def abstract(view, lab, co, n, image):
    """image of the fact (lab, co) in context n -> template; None if not expressible (not size-independent)"""
    if view["image_facts"] is None:
        return ("const", image)
    fs = view["image_facts"](image)
    others = [k for k in view["elements"](n) if k not in co]
    abs_ = set()
    for _, f in fs:
        abs_.add(tuple(("v", co.index(u)) if u in co else ("*",) for u in f))
    # wildcard universality: every instance of an abstract fact must be present
    have = {f for _, f in fs}
    for a in abs_:
        if not all(_inst(a, co, combo) in have for combo in _combos(a, others)):
            return None
    return ("pattern", sorted(abs_))


def _combos(a, others):
    k = sum(1 for p in a if p[0] == "*")
    if k == 0:
        return [()]
    import itertools
    return list(itertools.product(others, repeat=k))


def _inst(a, co, combo):
    it = iter(combo)
    return tuple(co[p[1]] if p[0] == "v" else next(it) for p in a)


def instantiate(view, tpl, lab, co, n):
    if tpl[0] == "const":
        return tpl[1]
    elems = [k for k in view["elements"](n) if k not in co]      # wildcard = a context element other than the coordinates
    out = []
    for a in tpl[1]:
        stars = [i for i, p in enumerate(a) if p[0] == "*"]
        import itertools
        for combo in itertools.product(elems, repeat=len(stars)):
            it = iter(combo)
            out.append(tuple(co[p[1]] if p[0] == "v" else next(it) for p in a))
    return view["build"](n, out)


FIT_FALLBACK = False      # AR24 (contract L3_AR24): set by the engine
UNIT_BASE = False         # AR24b: observe F(empty) as a base point instead of assuming the union identity


# ------------------------------------------------------------------ pure-data spec (AR24)
def to_spec(F, status=None):
    def tl(t):
        return ["const", list(t[1]) if isinstance(t[1], tuple) else t[1]] if t[0] == "const" else \
            ["pattern", [[list(p) for p in a] for a in t[1]]]
    return {"form": "FACT", "dom": F.dom, "comb": F.comb, "status": status,
            "T": [[k[0], list(k[1]), tl(t)] for k, t in F.T.items()]}


def from_spec(spec):
    T = {}
    for lab, pat, t in spec["T"]:
        if t[0] == "const":
            T[(lab, tuple(pat))] = ("const", tuple(t[1]) if isinstance(t[1], list) else t[1])
        else:
            T[(lab, tuple(pat))] = ("pattern", [tuple(tuple(p) for p in a) for a in t[1]])
    return FactLaw(spec["dom"], spec["comb"], T)


# ------------------------------------------------------------------ the construction
MEMO = False   # AR30 (option fact_memo): per-law cache of atom images by (label, coordinates, size)


class FactLaw:
    def __init__(self, dom, comb, templates):
        self.dom, self.comb, self.T = dom, comb, templates
        self._memo = {}
        self.view = VIEWS[dom]

    def __call__(self, x):
        v = self.view
        loop3.set_dom(self.dom)
        c = loop2.BINARY[self.comb]
        if "count" in v and v["facts"](x) is None:      # many identical facts: doubling (associative combiner)
            tpl = self.T.get(fact_class(None, ()))
            if tpl is None:
                return None
            return _power(c, tpl[1], v["count"](x))
        n = v["context"](x)
        imgs = []
        memo = getattr(self, "_memo", None) if MEMO else None
        if ("unit", ()) in self.T:                       # AR24b: the observed image of the empty value starts the fold
            # AR25 fix: the semantics come from the spec's data (a unit template present), not from a module flag
            imgs.append(instantiate(v, self.T[("unit", ())], "unit", (), n))
        for lab, co in v["facts"](x):
            if memo is not None and (lab, co, n) in memo:      # AR30: an atom's image at size n is computed once per law
                imgs.append(memo[(lab, co, n)]); continue
            tpl = self.T.get(fact_class(lab, co))
            if tpl is None:
                return None
            im = instantiate(v, tpl, lab, co, n)
            if memo is not None:
                memo[(lab, co, n)] = im
            imgs.append(im)
        if not imgs:
            return _unit(self.dom, x)
        acc = imgs[0]
        for w in imgs[1:]:
            acc = ap(c, acc, w)
            if acc is None:
                return None
        return acc


def _unit(dom, x):
    return {"rel": (x[0], 0) if isinstance(x, tuple) else None, "list": (), "nat": 0}[dom]


def _power(c, v, k):
    if k == 0:
        return 0
    acc, base = None, v
    while k:
        if k & 1:
            acc = base if acc is None else ap(c, acc, base)
        k >>= 1
        if k:
            base = ap(c, base, base)
    return acc


def construct(dom, evidence, ask, seed="AR23"):
    """returns (law, info). Observations: one representative fact per class (in the representative context), then
    predictions at larger sizes. No universe enumeration."""
    v = VIEWS[dom]
    loop3.set_dom(dom)
    obs = dict(evidence)
    info = {"queries": 0, "classes": 0}
    r = random.Random(seed + repr(sorted(map(repr, obs))[:2]))

    def get(x):
        if x not in obs:
            obs[x] = ask(x); info["queries"] += 1
        return obs[x]
    # classes: from the evidence inputs' facts (and, for labelled facts, every label seen)
    classes = {}
    for x in list(obs):
        fs = v["facts"](x)
        if fs is None:
            fs = [(None, ())]
        for lab, co in fs:
            classes.setdefault(fact_class(lab, co), (lab, co))
    if dom == "list":
        for a in (0, 1, 2, 3):
            classes.setdefault(fact_class(a, ()), (a, ()))
    info["classes"] = len(classes)
    T = {}
    n0 = v["rep_context"]
    for key, (lab, co) in classes.items():
        if n0 is not None:                               # a representative fact of this class in the representative context
            co = tuple(range(len(set(co))))
            co = tuple(co[i] for i in key[1])
        x1 = v["single"](lab, co, n0)
        y1 = get(x1)
        if y1 is None:
            return None, dict(info, why="base unavailable")
        tpl = abstract(v, lab, co, n0, y1)
        if tpl is None:
            return None, dict(info, why="image not size-independent")
        T[key] = tpl
    if UNIT_BASE:                                         # AR24b: the empty value is a base point (not assumed)
        e = {"rel": (n0, 0), "list": (), "nat": 0}[dom]
        y0 = get(e)
        if y0 is None:
            return None, dict(info, why="unit image unavailable")
        tpl = abstract(v, "unit", (), n0, y0)
        if tpl is None:
            return None, dict(info, why="unit image not size-independent")
        T[("unit", ())] = tpl
    alive = []
    for c in loop2.BINARY:
        F = FactLaw(dom, c, T)
        if all(F(x) == y for x, y in obs.items()):
            alive.append(F)
    if not alive:
        return None, dict(info, why="no consistent combiner")
    checks = v["check_inputs"](r)                         # size generalisation: predictions at larger sizes
    if FIT_FALLBACK:                                      # AR24: None (undefined) = outside the target's domain, not a
        done = []                                         # refutation; replaced by a check at the fit sizes
        for x in checks:
            y = get(x)
            if y is None and dom == "rel":
                x = (r.choice((2, 3)), 0)
                x = (x[0], r.getrandbits(x[0] * x[0]))
                y = get(x)
            if y is None:
                continue
            done.append(x)
            alive = [F for F in alive if F(x) == y]
        if not done:
            return None, dict(info, why="no size check available")
        checks = done
    else:
        for x in checks:
            y = get(x)
            alive = [F for F in alive if F(x) == y]
    if not alive:
        return None, dict(info, why="size check refuted")
    if len({F.comb for F in alive}) > 1 and len({tuple(F(x) for x in checks) for F in alive}) > 1:
        return None, dict(info, why="ambiguous")
    F = alive[0]
    return F, dict(info, why="constructed", comb=F.comb, templates={repr(k): repr(t) for k, t in T.items()},
                   status=f"OBSERVED(size checks at {[_size(dom, x) for x in checks]})")


def _size(dom, x):
    return {"rel": lambda: x[0], "list": lambda: len(x), "nat": lambda: x}[dom]()
