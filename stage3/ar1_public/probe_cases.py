# Copied from Codex research/codex-architecture-evidence-20261209 @6a767fd9 (public EVAL1 materials; regression and cause diagnosis only). Only change: SEAL.json path is local.
"""Evaluator-only sealed goals expressed using existing LOOP operations."""

from dataclasses import dataclass
from itertools import product
import json
from pathlib import Path
from random import Random


ROOT=Path(__file__).resolve().parents[2]


def edges(g):
    n,bits=g
    return {(u,v) for u in range(n) for v in range(n) if bits>>(u*n+v)&1}


def graph(g, pairs):
    n=g[0]
    return n,sum(1<<(u*n+v) for u,v in pairs)


def rev(pairs):
    return {(v,u) for u,v in pairs}


def square(pairs):
    return {(u,z) for u,v in pairs for w,z in pairs if w==v}


def rel_a(g):
    return graph(g,{(v,u) for u,v in edges(g) if u!=v})


def rel_b(g):
    present=edges(g)
    return graph(g,rev(present)-present)


def rel_c(g):
    return graph(g,square(edges(rel_a(g)))-edges(g))


def rel_d(g):
    return graph(g,square(edges(rel_b(g)))|edges(g))


def rel_e(g):
    return graph(g,rev(edges(g))-edges(rel_c(g)))


def rel_f(g):
    p=edges(rel_d(g))
    return graph(g,edges(g)&p&rev(p))


def nat_a(x):
    return 4*x+2


def nat_b(x):
    return nat_a(x)**2+x


def nat_c(x):
    return (nat_b(x)**2+x)//2


def seq_a(xs):
    return tuple(sorted(xs))[1::2]


def seq_b(xs):
    return xs[-1:]+seq_a(xs)[::-1]


def seq_c(xs):
    return tuple((x+1)%4 for x in seq_b(xs)[1:]+xs)


@dataclass(frozen=True)
class Task:
    name:str
    domain:str
    generation:int
    function:object
    witness:object
    parent:object=None
    form:str='regular'


TASKS=(
    Task('g1a','rel',1,rel_a,('inter',('conv','x'),('comp',('ident','x')))),
    Task('g1b','rel',1,rel_b,('inter',('comp','x'),('conv','x'))),
    Task('n1','nat',1,nat_a,('dbl',('inc',('dbl','x')))),
    Task('s1','list',1,seq_a,('odds',('sort','x'))),
    Task('g2a','rel',2,rel_c,('inter',('compose','r','r'),('comp','u')),rel_a),
    Task('g2b','rel',2,rel_d,('union',('compose','r','r'),'u'),rel_b),
    Task('n2','nat',2,nat_b,('add',('sq','r'),'u'),nat_a),
    Task('s2','list',2,seq_b,('cat',('last','u'),('rev','r')),seq_a),
    Task('g3a','rel',3,rel_e,('inter',('comp','r'),('conv','u')),rel_c),
    Task('g3b','rel',3,rel_f,('inter',('inter','r',('conv','r')),'u'),rel_d),
    Task('n3','nat',3,nat_c,('half',('add',('sq','r'),'u')),nat_b),
    Task('s3','list',3,seq_c,('inc',('cat',('tail','r'),'u')),seq_b),
)


def inputs(task,kind):
    seal=json.loads((Path(__file__).resolve().parent/'probe_SEAL.json').read_bytes())['seed']
    rng=Random(f'{seal}/{task.name}/{kind}')
    if task.domain=='rel':
        sizes=(2,3) if kind=='fit' else (4,5,6)
        values=[(n,rng.getrandbits(n*n)) for n in (rng.choice(sizes) for _ in range(160))]
        if kind=='hidden':
            values=[*((n,bits) for n in range(1,4) for bits in range(1<<(n*n))),*values]
    elif task.domain=='nat':
        values=[0,1,2,*(rng.randrange(3,121) for _ in range(120))] if kind=='fit' else [*range(240),*(rng.randrange(240,1000) for _ in range(80))]
    else:
        values=[(),(0,),*(tuple(rng.randrange(4) for _ in range(rng.randrange(2,15))) for _ in range(150))]
        if kind=='hidden':
            values=[*(xs for n in range(5) for xs in product(range(4),repeat=n)),*values]
    return list(dict.fromkeys(values))


def initial(task):
    return [(x,task.function(x)) for x in inputs(task,'fit')[:16]]


def hidden(task,excluded):
    return [x for x in inputs(task,'hidden') if x not in excluded]
