# Copied verbatim from Codex research/codex-architecture-evidence-20261209 @6a767fd9 (public EVAL1 materials; AR1 uses them for regression and cause diagnosis only). Only change: DEPLOY path from AR1_DEPLOY.
"""Conventional semantic-vector enumeration over EVAL1's L2 and C1 term grammar."""

import json
from pathlib import Path
import sys
from types import ModuleType

import os
DEPLOY = Path(os.environ['AR1_DEPLOY'])
sys.path.insert(0,str(DEPLOY))
sys.modules.setdefault('resource',ModuleType('resource'))
import loop2
import loop3
import l3s5_axiom as axiom
import l3s7_axiom as logic


def conv(value):
    return tuple(map(conv,value)) if isinstance(value,list) else value


def generate_terms(leaves, depth, evaluate, target, wrap):
    return [wrap(term,size) for term,size,vector in axiom.enum_terms(leaves,evaluate,depth)
            if vector==target]


def candidates(samples, library):
    xs,ys = map(tuple,zip(*samples))
    axiom.COMPOSE = True
    found = generate_terms([('x',xs)],4,lambda t,i:axiom.ev_x(t,xs[i]),ys,
                           lambda t,n:dict(form='L2',t=repr(t),size=n))
    for entry in library:
        spec = logic._norm(entry['spec'])
        predict = logic.predictor(spec)
        rs = tuple(predict(x) for x in xs)
        if any(r is None for r in rs):
            continue
        found.extend(generate_terms(
            [('u',xs),('r',rs)],3,lambda t,i:axiom.ev_xr(t,xs[i],rs[i]),ys,
            lambda t,n:dict(form='C1',t=repr(t),size=n,concept_family=f"lib:{entry['id']}",concept=spec)))
    return sorted(found,key=lambda s:logic.LT(s,max(2,len(library))))


def send(message):
    print(json.dumps(message),flush=True)


def main():
    public = json.loads(sys.stdin.readline())['public']
    loop3.set_dom(public['domain'])
    tid = public['tasks'][0]['id']
    samples = [(conv(x),conv(y)) for x,y in public['tasks'][0]['fit']]
    pool = [conv(x) for x in public['probe_pool'] if conv(x) not in dict(samples)]
    library = public['library']
    found = candidates(samples,library)
    fit_count = len(found)
    queries = 0
    for _ in range(public['query_cap']):
        predictors = [logic.predictor(spec) for spec in found]
        choice = next((x for x in pool if len({p(x) for p in predictors[:32]})>1),None)
        if choice is None:
            break
        send(['observe',tid,choice])
        value = conv(json.loads(sys.stdin.readline()))
        samples.append((choice,value))
        pool.remove(choice)
        found = candidates(samples,library)
        queries += 1
    spec = found[0] if found and logic.LT(found[0],max(2,len(library)))<sum(logic.vbits(y) for _,y in samples) else None
    row = dict(spec=spec,status=None,queries=queries,fit_candidates=fit_count)
    send(['result',dict(records={tid:row},library=[dict(id=tid,spec=spec)] if spec else [])])


if __name__=='__main__':
    main()
