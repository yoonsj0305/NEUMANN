"""Phase C-3 isolation checks (development data only).
static  every nsub module: no `global`, no import of loop2/loop3/loop3_suite/l3* modules, and module-level names
        bound only to immutable values (numbers, strings, tuples, frozensets, read-only mappings), functions, classes
order   one process, work-unit mode: REL[:25] ML -> REL[:25] STD -> contaminate foreign shared state
        (loop3.set_dom("list"), loop3_suite.NAT["U"]["inc"] rebound, loop2 globals rebound, an attempt to write the
        substrate's own operation table) -> REL[:25] ML again; each must equal the same run in a separate process
frozen  the same contamination around the frozen AR58 engine in one process (CPU mode), for comparison only
imports the same run in fresh processes after importing modules that rebind loop2/loop3 globals at import time
        (l3lst sets the domain on import; loop3.set_dom("list")) and before them; all must be identical
files   every file the engine process opens during a run (audit hook): no file holding hidden terms may appear
state   knowledge records after a run: observed values never overwritten (obs == the table it was built from,
        claim.agrees_on == obs indices), predictions disjoint from observations, structure (lib) apart from claim (meta)
Usage: python3 l3pc_iso.py static | order | frozen | imports | files | state"""
import ast, io, json, os, subprocess, sys, contextlib, types
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/phaseC")
K = json.load(open(os.path.join(HERE, "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]
FORBID = ("loop2", "loop3", "loop3_suite", "loop3_dev")


def static():
    res = {}
    d = os.path.join(HERE, "nsub")
    for f in sorted(os.listdir(d)):
        if not f.endswith(".py"):
            continue
        t = ast.parse(open(os.path.join(d, f)).read())
        bad = []
        for n in ast.walk(t):
            if isinstance(n, ast.Global):
                bad.append(f"global {n.names}")
            if isinstance(n, ast.Import):
                bad += [f"import {a.name}" for a in n.names if a.name.split(".")[0] in FORBID or a.name.startswith("l3")]
            if isinstance(n, ast.ImportFrom) and n.module and (n.module.split(".")[0] in FORBID or n.module.startswith("l3")):
                bad.append(f"from {n.module}")
        for n in t.body:
            if isinstance(n, (ast.Assign, ast.AnnAssign)):
                v = n.value
                ok = isinstance(v, ast.Constant) or (isinstance(v, ast.Tuple) and all(isinstance(e, (ast.Constant, ast.Call)) for e in v.elts)) \
                    or (isinstance(v, ast.Call) and getattr(v.func, "id", getattr(v.func, "attr", "")) in ("frozenset", "MappingProxyType", "_RO", "object")) \
                    or (isinstance(v, ast.BinOp)) or (isinstance(v, ast.Call) and getattr(v.func, "attr", "") in ("dirname", "abspath", "join"))
                if not ok:
                    bad.append(f"module-level {ast.unparse(n)[:60]}")
        res[f] = bad
    json.dump(res, open(os.path.join(OUT, "c3_static.json"), "w"), indent=1)
    print(json.dumps(res, indent=0))
    return res


def _run_in_process(stream, arm, n, audit=None):
    from nsub.ctx import Config, Context
    from nsub import run as R
    ctx = Context(Config(**R.CONFIGS["C2c"]), "wu", K)
    with contextlib.redirect_stdout(io.StringIO()):
        out = R.run_stream(R.fit_view(stream)[:n], arm, ctx, audit)
    return [(t["id"], t["struct"], t["predictions"], t["apps"], t["calls"]) for t in out]


def _run_subprocess(stream, arm, n, pre=""):
    code = f"import json,sys; sys.path.insert(0,{HERE!r}); {pre}; import l3pc_iso as I; json.dump(I._run_in_process({stream!r},{arm!r},{n}), sys.stdout)"
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=HERE, env=dict(os.environ, PYTHONHASHSEED="0"))
    return [tuple(x) for x in json.loads(r.stdout)]


def _norm(x):
    return json.loads(json.dumps(x))


def contaminate():
    import loop2, loop3, loop3_suite
    loop3.set_dom("list")
    loop3_suite.NAT["U"]["inc"] = lambda n: n + 2
    loop2.UNARY = {"inc": lambda n: n + 3}
    loop2.DOM = {"big": lambda v: False, "name": "rel"}
    from nsub import sem
    try:
        sem._U["inc"] = lambda n: n + 4
        return "substrate table WRITABLE"
    except TypeError:
        return "substrate table read-only (write refused)"


def order(n=25):
    res = {}
    a1 = _run_in_process("REL", "ML", n)
    b1 = _run_in_process("REL", "STD", n)
    res["write_attempt"] = contaminate()
    a2 = _run_in_process("REL", "ML", n)
    a_sep, b_sep = _run_subprocess("REL", "ML", n), _run_subprocess("REL", "STD", n)
    res["ML_first_vs_separate_identical"] = _norm(a1) == _norm(a_sep)
    res["STD_after_ML_vs_separate_identical"] = _norm(b1) == _norm(b_sep)
    res["ML_after_contamination_vs_separate_identical"] = _norm(a2) == _norm(a_sep)
    res["n_tasks"] = n
    json.dump(res, open(os.path.join(OUT, "c3_order.json"), "w"), indent=1)
    print(res)


def frozen(n=25):
    import l3p1 as P
    st = json.load(open(os.path.join(HERE, "results/L3/ar58/streams.json")))
    os.makedirs("/tmp/pc_iso", exist_ok=True)
    json.dump({"REL": st["REL"][:n]}, open("/tmp/pc_iso/streams.json", "w"))
    P.OUT = "/tmp/pc_iso"
    with contextlib.redirect_stdout(io.StringIO()):
        P.run("REL", "ML", "/tmp/pc_iso/a")
    a = [(r["id"], r["verdict"], r["struct"]) for r in json.load(open("/tmp/pc_iso/a/REL_ML.json"))["rows"]]
    w = contaminate()
    err = None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            P.run("REL", "ML", "/tmp/pc_iso/b")
        b = [(r["id"], r["verdict"], r["struct"]) for r in json.load(open("/tmp/pc_iso/b/REL_ML.json"))["rows"]]
    except Exception as e:
        b, err = None, repr(e)[:200]
    res = {"contamination": w, "error": err, "identical": a == b if b else False,
           "differing_tasks": [x[0] for x, y in zip(a, b) if x != y] if b else None,
           "solved_before_after": [sum(x[1] == "VERIFIED" for x in a), sum(y[1] == "VERIFIED" for y in b) if b else None]}
    json.dump(res, open(os.path.join(OUT, "c3_frozen_contamination.json"), "w"), indent=1)
    print(res)


def imports(n=25):
    base = _run_subprocess("REL", "ML", n)
    res = {}
    for name, pre in (("l3lst imported first", "import l3lst"), ("loop3.set_dom('list') first", "import loop3; loop3.set_dom('list')"),
                      ("loop3_suite.NAT inc rebound first", "import loop3_suite; loop3_suite.NAT['U']['inc'] = (lambda n: n + 2)")):
        res[name] = _norm(_run_subprocess("REL", "ML", n, pre)) == _norm(base)
    json.dump(res, open(os.path.join(OUT, "c3_imports.json"), "w"), indent=1)
    print(res)


def files(n=25):
    code = ("import sys,json; sys.path.insert(0,%r); opened=[]\n"
            "sys.addaudithook(lambda e,a: opened.append(str(a[0])) if e=='open' and isinstance(a[0],str) else None)\n"
            "import l3pc_iso as I; I._run_in_process('REL','ML',%d)\n"
            "print(json.dumps(sorted(set(p for p in opened if not p.endswith(('.py','.pyc','.so')) and '/lib/python' not in p))))") % (HERE, n)
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=HERE, env=dict(os.environ, PYTHONHASHSEED="0"))
    opened = json.loads(r.stdout.strip().splitlines()[-1])
    hidden = [p for p in opened if p.endswith("streams.json") and "phaseC" not in p]
    res = {"files_opened": opened, "hidden_term_files_opened": hidden}
    json.dump(res, open(os.path.join(OUT, "c3_files.json"), "w"), indent=1)
    print(res)


def state(n=75):
    from nsub import run as R
    audit = {}
    _run_in_process("REL", "ML", n, audit)
    lib, meta = audit["lib"], audit["meta"]
    v = {"knowledge": len(lib), "obs_overlap_pred": 0, "claim_mismatch": 0, "missing_claim": 0, "structure_in_meta": 0}
    fit = {o["id"]: o for o in R.fit_view("REL")}
    def walk(f):
        yield f
        if f.struct[0] == "R":
            yield from walk(f.sub)
    for cid, f in lib.items():
        for g in walk(f):
            v["obs_overlap_pred"] += len(set(g.obs) & set(g.pred))
        m = meta[cid]
        if "claim" not in m:
            v["missing_claim"] += 1
        elif m["claim"]["agrees_on"] != sorted(f.obs):
            v["claim_mismatch"] += 1
        if cid.startswith("L"):
            o = fit[cid[1:]]
            if {o["offset"] + j: x for j, x in enumerate(o["fit"])} != f.obs:
                v["claim_mismatch"] += 1
        v["structure_in_meta"] += sum(1 for x in m.values() if hasattr(x, "struct"))
    json.dump(v, open(os.path.join(OUT, "c3_state.json"), "w"), indent=1)
    print(v)


if __name__ == "__main__":
    {"static": static, "order": order, "frozen": frozen, "imports": imports, "files": files, "state": state}[sys.argv[1]]()
