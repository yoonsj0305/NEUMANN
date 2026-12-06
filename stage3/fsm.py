"""Latent-state concept formation (2026-12-04).

When nothing in the execution language fits, the system invents latent states: two input prefixes are taken to be
the same state when none of their observed futures disagree (behavioural / Nerode equivalence). States are not given
by a person; they are formed from the data by red-blue state merging over the prefix tree of the training inputs.
The result is a new execution unit kept as pure data (transition table + output table), usable inside programs.

Learning-method improvement: the merge rule has a parameter (how much shared evidence a merge needs). The system
chooses it by self-validation on its own data (learn on 80%, check on 20%), and keeps a record of which values
worked, trying the most successful first on the next problem.
"""
import random
import time
import wclock

EVIDENCE_PRIOR = {}          # evidence threshold -> successes so far (learned across problems)


def pta(pairs):
    """prefix tree; edges carry the output emitted on that input symbol (Mealy). None if data conflict."""
    ch, out = [{}], [{}]
    for x, y in pairs:
        if len(x) != len(y):
            return None
        s = 0
        for a, o in zip(x, y):
            if a in ch[s]:
                o0 = out[s][a]
                if o0 is not None and o is not None and o0 != o:     # None = output not observed (partial labels)
                    return None
                if o0 is None:
                    out[s][a] = o
                s = ch[s][a]
            else:
                ch.append({}); out.append({})
                ch[s][a] = len(ch) - 1; out[s][a] = o
                s = ch[s][a]
    return ch, out


def learn(pairs, k_evidence=1, cap=200_000):
    t = pta(pairs)
    if t is None:
        return None
    ch, out = t
    rep = list(range(len(ch)))                    # node -> representative (red state)
    red = [0]
    order = []                                    # blue candidates in breadth-first (shortlex) order
    q = [0]
    while q:
        n = q.pop(0)
        for a in sorted(ch[n]):
            order.append(ch[n][a]); q.append(ch[n][a])
    # the learned machine lives on red states; transitions of a red state may point into unmerged tree nodes
    dch = {0: dict(ch[0])}; dout = {0: dict(out[0])}
    work = [0]

    def find(n):
        while rep[n] != n:
            n = rep[n]
        return n

    def fold_check(r, b, overlay_ch, overlay_out, ev):
        """fold tree node b into machine state r (read-only, with an overlay); return evidence or -1 on conflict"""
        work[0] += 1
        wclock.tick("fold_check")
        if work[0] > cap:
            return -1
        rc = overlay_ch.get(r, dch.get(r, {}))
        ro = overlay_out.get(r, dout.get(r, {}))
        for a, bn in ch[b].items():
            if a in rc:
                if ro[a] is not None and out[b][a] is not None:
                    if ro[a] != out[b][a]:
                        return -1
                    ev += 1
                elif ro[a] is None and out[b][a] is not None:     # learn the unobserved output from the merged node
                    nc = dict(rc); no = dict(ro); no[a] = out[b][a]
                    overlay_ch[r] = nc; overlay_out[r] = no; rc, ro = nc, no
                tgt = rc[a]
                tgt = find(tgt) if tgt in dch or rep[tgt] != tgt else tgt
                if tgt in dch:
                    ev = fold_check(tgt, bn, overlay_ch, overlay_out, ev)
                    if ev < 0:
                        return -1
                else:
                    ev = fold_tree(tgt, bn, ev)
                    if ev < 0:
                        return -1
            else:
                nc = dict(rc); no = dict(ro); nc[a] = bn; no[a] = out[b][a]
                overlay_ch[r] = nc; overlay_out[r] = no; rc, ro = nc, no
        return ev

    def fold_tree(t1, t2, ev):
        """two tree nodes (not yet merged): outputs must agree wherever both are defined"""
        work[0] += 1
        if work[0] > cap:
            return -1
        for a, bn in ch[t2].items():
            if a in ch[t1]:
                o1, o2 = out[t1][a], out[t2][a]
                if o1 is not None and o2 is not None and o1 != o2:
                    return -1
                ev = fold_tree(ch[t1][a], bn, ev + (o1 is not None and o2 is not None))
                if ev < 0:
                    return -1
        return ev

    parent = {}
    for n in range(len(ch)):
        for a, c in ch[n].items():
            parent[c] = (n, a)
    for b in order:
        if rep[b] != b:
            continue
        p, a = parent[b]
        pr = find(p)
        if pr not in dch:          # its parent was itself folded away under another state: unreachable now
            continue
        if dch[pr].get(a) != b:    # already redirected
            continue
        merged = False
        for r in red:
            ov_c, ov_o = {}, {}
            ev = fold_check(r, b, ov_c, ov_o, 0)
            if ev >= k_evidence:
                # commit: redirect parent edge, apply overlay, mark subtree as represented by r's side
                dch[pr][a] = r
                for s_, c_ in ov_c.items():
                    dch[s_] = c_
                for s_, o_ in ov_o.items():
                    dout[s_] = o_
                stack = [(r, b)]
                while stack:
                    rr, bb = stack.pop()
                    rep[bb] = rr
                    for a2, bn in ch[bb].items():
                        tgt = dch[rr].get(a2)
                        if tgt is not None and tgt in dch and tgt != bn:
                            stack.append((tgt, bn))
                merged = True
                break
            if work[0] > cap:
                return None
        if not merged:
            red.append(b)
            dch[b] = dict(ch[b]); dout[b] = dict(out[b])
    # close: transitions into unmerged tree nodes that became red are fine; others are resolved through rep
    states = {s: i for i, s in enumerate(red)}
    delta, lam = {}, {}
    for s in red:
        for a, tg in dch[s].items():
            tg = tg if tg in states else find(tg)
            if tg in states:
                delta[(states[s], a)] = states[tg]; lam[(states[s], a)] = dout[s][a]
    return {"n_states": len(red), "delta": delta, "lam": lam}


def run(m, x):
    s, out = 0, []
    for a in x:
        if (s, a) not in delta_of(m):
            return None
        out.append(m["lam"][(s, a)]); s = m["delta"][(s, a)]
    return tuple(out)


def delta_of(m):
    return m["delta"]


def form_concept(pairs, rng_seed=0, candidates=(1, 2, 3, 5, 8)):
    """self-validated choice of the evidence threshold, ordered by what worked before; returns machine, k, trials"""
    r = random.Random(rng_seed)
    idx = list(range(len(pairs))); r.shuffle(idx)
    cut = int(0.8 * len(idx))
    tr = [pairs[i] for i in idx[:cut]]; va = [pairs[i] for i in idx[cut:]]
    order = sorted(candidates, key=lambda k: (-EVIDENCE_PRIOR.get(k, 0), k))
    trials = 0
    for k in order:
        trials += 1
        m = learn(tr, k)
        if m is None:
            continue
        if all(run(m, x) == tuple(y) for x, y in va):
            full = learn(pairs, k)
            if full is not None and all(run(full, x) == tuple(y) for x, y in pairs):
                EVIDENCE_PRIOR[k] = EVIDENCE_PRIOR.get(k, 0) + 1
                return full, k, trials
    return None, None, trials


def agrees(m, x, y):
    """the machine reproduces every observed output (None = not observed)"""
    r = run(m, x)
    return r is not None and len(r) == len(y) and all(b is None or a == b for a, b in zip(r, y))   # contract C06


def form_concept_partial(pairs, rng_seed=0, candidates=(1, 2, 3, 5, 8)):
    """form_concept for partially observed outputs (2026-12-05): same self-validated threshold choice"""
    r = random.Random(rng_seed)
    idx = list(range(len(pairs))); r.shuffle(idx)
    cut = int(0.8 * len(idx))
    tr = [pairs[i] for i in idx[:cut]]; va = [pairs[i] for i in idx[cut:]]
    order = sorted(candidates, key=lambda k: (-EVIDENCE_PRIOR.get(k, 0), k))
    trials = 0
    for k in order:
        trials += 1
        m = learn(tr, k)
        if m is None:
            continue
        if all(agrees(m, x, y) for x, y in va):
            full = learn(pairs, k)
            if full is not None and all(agrees(full, x, y) for x, y in pairs):
                EVIDENCE_PRIOR[k] = EVIDENCE_PRIOR.get(k, 0) + 1
                return full, k, trials
    return None, None, trials


def to_json(m):
    return {"n_states": m["n_states"], "delta": [[s, a, t] for (s, a), t in m["delta"].items()],
            "lam": [[s, a, o] for (s, a), o in m["lam"].items()]}


class FSMModule:
    """a learned machine as an execution unit of the library (arity 1, pure data)"""
    def __init__(self, name, machine):
        self.name, self.machine, self.arity, self.kind, self.memo = name, machine, 1, "fsm", {}
        self.spec = {"name": name, "kind": "fsm", "machine": to_json(machine)}

    def call_many(self, args):
        return [run(self.machine, a[0]) for a in args]
