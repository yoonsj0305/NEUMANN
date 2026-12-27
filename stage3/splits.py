"""The ONE dev/eval split for the LOOP-3 suite (directive 2026-12-11, decision 1). Every runner and evaluator must
call guard() before touching a family: it refuses eval families, the permanently disqualified ones, and any family
list whose hash does not match the one written in the experiment contract."""
import hashlib, json, os
import loop3_suite as S

_HERE = os.path.dirname(os.path.abspath(__file__))
COMMIT = open(os.path.join(_HERE, "results/LOOP3_SUITE_COMMIT.txt")).read().strip().split("=")[1]
# exposed during development by the manual-split error of SR2-SR4 (BUGS.md 2026-12-10): never independent again
DISQUALIFIED = {("rel", "transitive_closure"), ("rel", "mutual_reachability"), ("rel", "strong_component_equivalence")}


def split(dom, fam):
    return S.split(dom, fam, COMMIT)


def families(dom, which):
    return [f for f in sorted(S.FAMILIES[dom]) if split(dom, f) == which and (dom, f) not in DISQUALIFIED]


def family_hash(pairs):
    return hashlib.sha256(json.dumps(sorted(pairs)).encode()).hexdigest()[:16]


def guard(pairs, expected_hash=None, allow_eval=False):
    """pairs: [(dom, fam)]. Raises unless every family is dev (or eval when explicitly allowed for a frozen engine),
    none is disqualified, and the list hash matches the contract's."""
    for dom, fam in pairs:
        if (dom, fam) in DISQUALIFIED:
            raise SystemExit(f"refused: {dom}/{fam} is permanently disqualified")
        if split(dom, fam) != "dev" and not allow_eval:
            raise SystemExit(f"refused: {dom}/{fam} is a sealed eval family")
    h = family_hash(pairs)
    if expected_hash is not None and h != expected_hash:
        raise SystemExit(f"refused: family list hash {h} != contract {expected_hash}")
    return h
