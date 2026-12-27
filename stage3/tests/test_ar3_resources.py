"""AR3 a: property tests for the two resource defects found in AR2 (contract results/L3/L3_AR3_CONTRACT.md, step a).
P1 TaskBudget is not an Exception (handlers `except Exception` in the search cannot swallow it)
P2 no bare `except:` / `except BaseException` in the deployed modules (they would swallow it again)
P3 random tasks under random small budgets stop within budget + 0.5 s as UNKNOWN(cpu budget), no defect
P4 predictors of random specs of every form (and of C1 over every form as a concept) never raise
P5 the discovery pipeline with knowledge of every form never raises
Run: cd stage3 && python3 -m pytest -q tests/test_ar3_resources.py   (deployment: AR3_DEPLOY, default deploy/neumann_worker_ar3)"""
import ast, json, os, random, subprocess, sys
import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEPLOY = os.environ.get("AR3_DEPLOY", os.path.join(os.path.dirname(HERE), "deploy", "neumann_worker_ar3"))
os.chdir(HERE)
sys.path.insert(0, HERE)
import loop2, loop3                                   # noqa: E402
import l3s5_axiom as X, l3s7_axiom as S7               # noqa: E402

CORPUS = json.load(open(os.path.join(HERE, "tests", "fixtures", "ar3_spec_corpus.json")))
SEEDS = range(int(os.environ.get("AR3_PROP_N", "40")))


def _modules():
    return sorted(f for f in os.listdir(DEPLOY) if f.endswith(".py"))


def test_p1_taskbudget_is_not_exception():
    tree = ast.parse(open(os.path.join(DEPLOY, "l3w_worker.py")).read())
    cls = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "TaskBudget"]
    assert cls and [ast.unparse(b) for b in cls[0].bases] == ["BaseException"]


def test_p2_no_handler_swallows_baseexception():
    bad = []
    for f in _modules():
        for n in ast.walk(ast.parse(open(os.path.join(DEPLOY, f)).read())):
            if isinstance(n, ast.ExceptHandler):
                t = ast.unparse(n.type) if n.type is not None else None
                if t is None or "BaseException" in t:
                    bad.append((f, n.lineno, t))
    assert bad == []


# ---------------------------------------------------------------- random specs
def rand_term(r, leaves, depth):
    U, B = list(loop2.UNARY), list(loop2.BINARY)
    if depth == 0 or r.random() < 0.3:
        return r.choice(leaves)
    if r.random() < 0.5:
        return (r.choice(U), rand_term(r, leaves, depth - 1))
    return (r.choice(B), rand_term(r, leaves, depth - 1), rand_term(r, leaves, depth - 1))


def rand_spec(r, dom, form):
    loop3.set_dom(dom)
    tx = lambda: repr(rand_term(r, ["x"], 3))
    tur = lambda: repr(rand_term(r, ["u", "r"], 3))
    if form == "L2":
        return {"form": "L2", "t": tx(), "size": 3}
    if form == "L4x":
        return {"form": "L4x", "a": tx(), "b": tx(), "p": tx(), "q": tx()}
    if form in ("L3", "L4r"):
        prog = [h for h, k in S7.dynamics(_inputs(r, dom, 24)).items() if k == "progressive"]   # the pipeline's L3 domain
        if not prog:
            return None
        h = r.choice(prog)
        x0 = r.choice(_inputs(r, dom, 1))
        base = [[repr(x0), _safe(lambda: loop2.UNARY[h](x0))]]
        if form == "L3":
            return {"form": "L3", "h": h, "t": tur(), "size": 3, "base": base}
        return {"form": "L4r", "h": h, "a": tur(), "b": tur(), "p": tur(), "q": tur(), "base": base}
    if form in ("K2", "K4"):
        c = repr(rand_term(r, ["x"], 2))
        base = {"form": form, "c": c, "c_value": r.randrange(0, 9), "c_size": 2}
        if form == "K2":
            return dict(base, t=tur(), size=3)
        return dict(base, a=tur(), b=tur(), p=tur(), q=tur())
    if form == "C2" and dom == "rel":
        return {"form": "C2", "laws": [repr(rand_term(r, ["x", "y"], 2)) for _ in range(r.randrange(1, 3))], "t": tur(), "size": 3}
    if form == "L1" and dom == "rel":
        return {"form": "L1", "kind": r.choice(("lfp", "gfp")), "axioms": [repr(rand_term(r, ["x", "y"], 2)) for _ in range(2)],
                "necessary": True}
    pool = CORPUS.get(dom, {}).get(form)
    return r.choice(pool) if pool else None


def _safe(f):
    try:
        return f()
    except Exception:
        return None


def _inputs(r, dom, k):
    if dom == "rel":
        out = []
        for _ in range(k):
            n = r.choice((1, 2, 3, 4))
            out.append((n, r.getrandbits(n * n)))
        return out
    if dom == "nat":
        return [r.choice((r.randrange(0, 40), r.randrange(0, 100000))) for _ in range(k)]
    return [tuple(r.randrange(4) for _ in range(r.randrange(0, 12))) for _ in range(k)]


FORMS = {"rel": ("L1", "L2", "L4x", "C1", "C2", "K2", "K4"), "nat": ("L2", "L3", "L4r", "L4x", "C1", "K2", "K4"),
         "list": ("L2", "L3", "L4r", "L4x", "C1", "K2", "K4")}


def _check_predictor(spec, xs):
    p = S7.predictor(S7._norm(spec))
    for x in xs:
        try:
            p(x)
        except Exception as e:                      # the AR2 defect: K4 concept raised ValueError inside C1
            raise AssertionError(f"{spec.get('form')} raised {type(e).__name__}: {e} on {x!r}\n{json.dumps(spec, default=str)[:400]}")


@pytest.mark.parametrize("seed", SEEDS)
def test_p4_predictors_total(seed):
    r = random.Random(f"AR3-P4/{seed}")
    for dom, forms in FORMS.items():
        loop3.set_dom(dom); X.COMPOSE = False
        xs = _inputs(r, dom, 12)
        for form in forms:
            spec = rand_spec(r, dom, form)
            if spec is None:
                continue
            _check_predictor(spec, xs)
            c1 = {"form": "C1", "concept_family": "lib:t", "concept": spec, "t": repr(rand_term(r, ["u", "r"], 2)), "size": 2}
            _check_predictor(c1, xs)


@pytest.mark.parametrize("dom", ["rel", "nat", "list"])
def test_p5_pipeline_with_every_form(dom):
    import l3s12_axiom as K12
    r = random.Random(f"AR3-P5/{dom}")
    loop3.set_dom(dom); X.COMPOSE = False
    target = S7.predictor({"form": "L2", "t": repr(rand_term(r, ["x"], 2)), "size": 2})
    xs = list(dict.fromkeys(_inputs(r, dom, 16)))
    fit = [(x, _safe(lambda: target(x))) for x in xs]

    class Obs:
        def __init__(self):
            self.fit, self.all, self.known = list(fit), list(fit), dict(fit)
            self.queries, self.denied, self.boundary, self.excluded, self.scope = 0, 0, [], [], None

        def y(self, v):
            return self.known.get(v)

        _get = y
    lib = [(f"lib:{form}", s) for form in FORMS[dom] for s in [rand_spec(r, dom, form)] if s is not None]
    K12.stage1(Obs(), dom, lib, {}, "L")


# ---------------------------------------------------------------- P3: the budget stops the worker
def _public_tasks():
    import l3ar_harness as H
    return [t for w in ("eval1", "probe", "attention") for t in H.public_tasks(w) if t.form == "regular"]


@pytest.mark.parametrize("seed", range(int(os.environ.get("AR3_P3_N", "8"))))
def test_p3_budget_stops_worker(seed):
    import l3ar_harness as H
    r = random.Random(f"AR3-P3/{seed}")
    task = r.choice(_public_tasks())
    budget = round(r.uniform(0.3, 3.0), 2)
    fit = task._fit()
    pub = {"domain": task.domain, "tasks": [{"id": "t1", "fit": [[H.enc(x), H.enc(y)] for x, y in fit]}], "library": [],
           "query_cap": 16, "task_cpu": budget, "price": 0}
    child = subprocess.Popen([sys.executable, "-B", "l3w_worker.py", "LQYFU"], cwd=DEPLOY, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    child.stdin.write(json.dumps({"kind": "law-session", "public": pub}) + "\n"); child.stdin.flush()
    report = None
    for line in child.stdout:
        msg = json.loads(line)
        if msg[0] == "result":
            report = msg[1]; break
        x = H.tup(msg[2])
        y = _safe(lambda: task.function(x))
        child.stdin.write(json.dumps(H.enc(y)) + "\n"); child.stdin.flush()
    child.stdin.close(); child.wait(timeout=60)
    assert child.returncode == 0 and report is not None, child.stderr.read()[-800:]
    rec = report["records"]["t1"]
    assert rec["cpu"] <= max(budget, rec.get("setup_cpu", 0)) + 0.5, (task.name, budget, rec["cpu"])   # setup is charged first
    if rec.get("cpu_budget_hit"):
        assert rec["status"] == "UNKNOWN(cpu budget)"
