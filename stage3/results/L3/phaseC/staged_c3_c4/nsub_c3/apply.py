"""P1 application. ev: a term on one environment (AR58 semantics, bottoms classified). Fn: an executable function
n -> value made of an observed base table plus a structure; observed values and computed predictions are kept apart.
A Fn's dependencies (the knowledge it refers to) are captured at construction, so its results are determined by
(structure, observations, semantics, dependency objects) and never by later changes of a library dict."""
from .sem import DOMAIN, RESOURCE, ERROR


def ev(t, env, ctx):
    if isinstance(t, str):
        return env[t]
    a = ev(t[1], env, ctx)
    if a is None:
        return None
    sem = ctx.sem
    try:
        if len(t) == 2:
            v = sem.U[t[0]](a)
        else:
            b = ev(t[2], env, ctx)
            v = None if b is None else sem.B[t[0]](a, b)
    except Exception:
        ctx.stats["bottom"][ERROR] += 1
        return None
    if v is None:
        ctx.stats["bottom"][DOMAIN] += 1
        return None
    if v > 10 ** 15:
        ctx.stats["bottom"][RESOURCE] += 1
        return None
    return v


class Fn:
    """struct: ("T", term, cid) or ("R", q, cid, sub_Fn). deps: {cid: Fn-like} captured when built."""
    def __init__(self, base, struct, deps, ctx):
        self.obs = dict(base)                       # observed values (never overwritten)
        self.pred = {}                              # computed values
        self.struct, self.deps, self.ctx = struct, deps, ctx
        self.lo = min(base)
        self.top = max(base)
        if struct[0] == "R":
            self.sub = struct[3]

    def get(self, m):
        v = self.obs.get(m)
        return self.pred.get(m) if v is None and m not in self.obs else v

    def __call__(self, n):
        if n in self.obs:
            return self.obs[n]
        if n in self.pred:
            return self.pred[n]
        if n < self.lo:
            return None
        for m in range(self.top + 1, n + 1):
            v = self.step(m)
            if v is None:
                return None
            self.pred[m] = v
            self.top = m
        return self.pred.get(n)

    def step(self, m):
        s = self.struct
        if s[0] == "T":
            _, t, cid = s
            env = {"x": m, "r1": self.get(m - 1), "r2": self.get(m - 2), "r3": self.get(m - 3)}
            if cid is not None:
                env["z"] = self.deps[cid](m)
            return ev(t, env, self.ctx)
        _, q, cid, sub = s
        qv = self.get(m - 1) if q == "r1" else self.deps[cid](m)
        sv = sub(m)
        if qv is None or sv is None:
            return None
        return None if self.ctx.sem.big(qv + sv) else qv + sv
