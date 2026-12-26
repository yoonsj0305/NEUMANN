"""Search = P2 construction + P3 observational-equivalence keys + P6 order/stop, over named leaf vectors.
enum_first is the AR58 (l3f55) enumerator: smallest term by operations whose vector equals the target; one term per
vector (the first constructed); a vector is dropped if any element is a bottom; deadline checked per outer vector.
Equal vectors mean equal ON THIS OBSERVATION SET only (keys are scoped to it); no general equivalence is claimed.

C-2 options (ctx.cfg), each verified separately:
  obs_key     one observational-equivalence index per enumeration (seen and current level in one dict, so a new vector
              is hashed for the membership test once instead of twice); bank keys carry the observation scope
  share_bank  one resumable generator per (scope, ordered leaves) within a task: a later call scans what was already
              built and resumes construction where it stopped (same order, so the same first term)
  skip_bound  with non-negative leaves, results of non-increasing operations are checked for None only"""
from .sem import NONINCREASING, BOUND


def _ok(t, need):
    return all(f"'{n}'" in repr(t) or t == n for n in need)


def _record(ctx, tag, depth, leaves, ys, max_ops, need, r, a0, c0):
    if ctx.trace is not None:
        import hashlib
        md5 = lambda x: hashlib.md5(repr(x).encode()).hexdigest()[:16]
        ctx.trace.append([tag, depth, md5(list(leaves.items())), md5(ys), max_ops, list(need), repr(r), ctx.apps[0] - a0])
    own = ctx.stats.setdefault("owner", {})             # cost ledger: work by the item that opened it (None = no knowledge)
    own[ctx.owner] = own.get(ctx.owner, 0) + ctx.apps[0] - a0
    st = ctx.stats["per_tag"].setdefault(tag, [0, 0, 0.0])
    st[0] += 1; st[1] += ctx.apps[0] - a0
    import time
    st[2] += time.process_time() - c0


def enum_first(leaves, ys, ctx, t_end, max_ops=None, need=(), tag="main", depth=0):
    import time
    a0, c0 = ctx.apps[0], time.process_time()
    if ctx.cfg.share_bank:
        r = _bank(ctx, leaves).first(ys, t_end, max_ops, need)
    else:
        r = _fresh(leaves, ys, ctx, t_end, max_ops, need)
    _record(ctx, tag, depth, leaves, ys, max_ops, need, r, a0, c0)
    return r


def _fresh(leaves, ys, ctx, t_end, max_ops, need):
    sem, now = ctx.sem, ctx.now
    U, B = sem.Ui, sem.Bi
    skip = ctx.cfg.skip_bound and all(min(v) >= 0 and max(v) <= BOUND for v in leaves.values() if v)
    if ctx.cfg.obs_key:
        return _fresh_keyed(leaves, ys, ctx, t_end, max_ops, need, skip)
    seen, lv = {}, {0: []}
    for name, v in leaves.items():
        if v not in seen:
            seen[v] = name; lv[0].append(v)
    if ys in seen and _ok(seen[ys], need):
        return seen[ys]
    s = 0
    while max_ops is None or s < max_ops:
        s += 1
        cur = {}
        for v in lv[s - 1]:
            if now() > t_end:
                return None
            t = seen[v]
            for name, op in U:
                try:
                    w = tuple(op(a) for a in v)
                except Exception:
                    continue
                if ((None in w) if (skip and name in NONINCREASING) else (max(w) > BOUND) if skip else any(b is None or b > BOUND for b in w)) or w in seen or w in cur:
                    continue
                cur[w] = (name, t)
                if w == ys and _ok(cur[w], need):
                    return cur[w]
        for a in range(0, s):
            for v1 in lv[a]:
                if now() > t_end:
                    return None
                t1 = seen[v1]
                for v2 in lv[s - 1 - a]:
                    t2 = seen[v2]
                    for name, op in B:
                        try:
                            w = tuple(op(p, q) for p, q in zip(v1, v2))
                        except Exception:
                            continue
                        if ((None in w) if (skip and name in NONINCREASING) else (max(w) > BOUND) if skip else any(b is None or b > BOUND for b in w)) or w in seen or w in cur:
                            continue
                        cur[w] = (name, t1, t2)
                        if w == ys and _ok(cur[w], need):
                            return cur[w]
        if not cur:
            return None
        seen.update(cur); lv[s] = list(cur)
    return None


def _fresh_keyed(leaves, ys, ctx, t_end, max_ops, need, skip):
    """the same enumeration with one key index (seen and the current level together)"""
    sem, now = ctx.sem, ctx.now
    U, B = sem.Ui, sem.Bi
    seen, lv = {}, {0: []}
    for name, v in leaves.items():
        if v not in seen:
            seen[v] = name; lv[0].append(v)
    if ys in seen and _ok(seen[ys], need):
        return seen[ys]
    s = 0
    while max_ops is None or s < max_ops:
        s += 1
        cur = []
        for v in lv[s - 1]:
            if now() > t_end:
                return None
            t = seen[v]
            for name, op in U:
                try:
                    w = tuple(op(a) for a in v)
                except Exception:
                    continue
                if ((None in w) if (skip and name in NONINCREASING) else (max(w) > BOUND) if skip else any(b is None or b > BOUND for b in w)) or w in seen:
                    continue
                seen[w] = (name, t); cur.append(w)
                if w == ys and _ok(seen[w], need):
                    return seen[w]
        for a in range(0, s):
            for v1 in lv[a]:
                if now() > t_end:
                    return None
                t1 = seen[v1]
                for v2 in lv[s - 1 - a]:
                    t2 = seen[v2]
                    for name, op in B:
                        try:
                            w = tuple(op(p, q) for p, q in zip(v1, v2))
                        except Exception:
                            continue
                        if ((None in w) if (skip and name in NONINCREASING) else (max(w) > BOUND) if skip else any(b is None or b > BOUND for b in w)) or w in seen:
                            continue
                        seen[w] = (name, t1, t2); cur.append(w)
                        if w == ys and _ok(seen[w], need):
                            return seen[w]
        if not cur:
            return None
        lv[s] = cur
    return None


# ---------------------------------------------------------------- shared, resumable bank (C-2 share_bank)
# The generator emits the AR58 enumeration as events in construction order:
#   ("L", s)        start of level s (the max_ops test point)
#   ("C", None)     a deadline test point (before each outer vector)
#   ("I", (w, t))   a new vector w with its first term t
# Each event carries the operation applications spent since the bank began (cum). A call replays cached events and
# resumes the generator past them. In work-unit mode the clock is charged the applications a fresh enumeration would
# have spent up to the stopping event (logical work), so search progress and answers equal C-1 while the real
# applications are fewer; the charged-but-not-performed applications are counted in ctx.stats["virtual_apps"].
class Bank:
    def __init__(self, leaves, ctx):
        self.ctx = ctx
        self.events = []                                # (kind, payload, cum)
        self.lv0 = {}
        for name, v in leaves.items():
            if v not in self.lv0:
                self.lv0[v] = name
        self.gen = self._gen(leaves)
        self.done = False
        self.cum = 0

    def _gen(self, leaves):
        ctx = self.ctx
        sem = ctx.sem
        U, B = sem.Ui, sem.Bi
        skip = ctx.cfg.skip_bound and all(min(v) >= 0 and max(v) <= BOUND for v in leaves.values() if v)
        keyed = ctx.cfg.obs_key
        seen = dict((v, n) for v, n in self.lv0.items())
        lv = {0: list(self.lv0)}
        s = 0
        while True:
            s += 1
            yield ("L", s)
            cur = {}
            for v in lv[s - 1]:
                yield ("C", None)
                t = seen[v]
                for name, op in U:
                    try:
                        w = tuple(op(a) for a in v)
                    except Exception:
                        continue
                    if ((None in w) if (skip and name in NONINCREASING) else (max(w) > BOUND) if skip else any(b is None or b > BOUND for b in w)) or w in seen or (not keyed and w in cur):
                        continue
                    cur[w] = (name, t)
                    if keyed:
                        seen[w] = cur[w]
                    yield ("I", (w, cur[w]))
            for a in range(0, s):
                for v1 in lv[a]:
                    yield ("C", None)
                    t1 = seen[v1]
                    for v2 in lv[s - 1 - a]:
                        t2 = seen[v2]
                        for name, op in B:
                            try:
                                w = tuple(op(p, q) for p, q in zip(v1, v2))
                            except Exception:
                                continue
                            if ((None in w) if (skip and name in NONINCREASING) else (max(w) > BOUND) if skip else any(b is None or b > BOUND for b in w)) or w in seen or (not keyed and w in cur):
                                continue
                            cur[w] = (name, t1, t2)
                            if keyed:
                                seen[w] = cur[w]
                            yield ("I", (w, cur[w]))
            if not cur:
                return
            if not keyed:
                seen.update(cur)
            lv[s] = list(cur)

    def _events(self):
        """cached events, then live ones (each appended to the cache as produced)"""
        for e in self.events:
            yield e, True
        if self.done:
            return
        ctx = self.ctx
        while True:
            a0 = ctx.apps[0]
            try:
                k, pl = next(self.gen)
            except StopIteration:
                self.cum += ctx.apps[0] - a0
                self.done = True
                return
            self.cum += ctx.apps[0] - a0
            e = (k, pl, self.cum)
            self.events.append(e)
            yield e, False

    def first(self, ys, t_end, max_ops, need):
        """the answer of a fresh AR58 enumeration: the first constructed term with vector ys if it satisfies need;
        if that first term lacks a needed leaf the vector is taken (one term per vector) and AR58 runs on to the
        deadline / max_ops / exhaustion and returns None: reproduced with the same stopping event"""
        ctx = self.ctx
        wu = ctx.mode == "wu"
        A0 = ctx.apps[0]
        blocked = False
        if ys in self.lv0:
            if _ok(self.lv0[ys], need):
                return self.lv0[ys]
            blocked = True
        replay_cum, live_started, cum = 0, False, 0
        stop = None
        for (k, pl, c), cached in self._events():
            if not cached and not live_started:
                live_started = True
                if wu:
                    ctx.stats["virtual_apps"] = ctx.stats.get("virtual_apps", 0) + replay_cum
                    ctx.apps[0] = A0 + replay_cum
            cum = c
            if cached:
                replay_cum = c
            now = (A0 + c) * ctx.k if wu else ctx.now()
            if k == "L":
                if max_ops is not None and pl > max_ops:
                    stop = "limit"; break
            elif k == "C":
                if now > t_end:
                    stop = "deadline"; break
            elif not blocked and pl[0] == ys:
                if _ok(pl[1], need):
                    self._charge(A0, c, wu, live_started)
                    return pl[1]
                blocked = True
        if stop is None:
            cum = self.cum
        self._charge(A0, cum, wu, live_started)
        return None

    def _charge(self, A0, cum, wu, live_started):
        if wu:
            if not live_started:
                self.ctx.stats["virtual_apps"] = self.ctx.stats.get("virtual_apps", 0) + cum
            self.ctx.apps[0] = A0 + cum


def _bank(ctx, leaves):
    key = (ctx.sem.id, tuple((n, v) for n, v in leaves.items()))        # scope = the leaves' observation vectors
    b = ctx.banks.get(key)
    if b is None:
        b = ctx.banks[key] = Bank(leaves, ctx)
    else:
        ctx.stats["bank_hits"] += 1
    return b
