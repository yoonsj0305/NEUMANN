"""AR1 local harness (evaluator side). One task per session; generation g gets the libraries returned in generation
g-1 of the same domain (only what workers returned: no evaluator memory edits). Scoring on hidden inputs.
Usage: python3 l3ar_harness.py SET ARM OUTDIR
  SET: eval1 | probe | attention | memory | D1 | D2      ARM: FULL | NOREV | MEMOFF | FROZEN | STD"""
import importlib.util, json, os, random, resource, subprocess, sys, time
import loop2, loop3, l3s7_axiom as S7, l3s13_axiom as K13, l3s15_axiom as C15
import l3ar_families as FAM

HERE = os.path.dirname(os.path.abspath(__file__))
DEV = "/home/claude/neumann/deploy/neumann_worker_ar1"
EVAL1 = "/home/claude/neumann/deploy/neumann_worker_eval1"
DEV2 = "/home/claude/neumann/deploy/neumann_worker_ar2"
ARMS = {"FULL": ("LVYFU", DEV, True), "NOREV": ("LVFU", DEV, True), "MEMOFF": ("LVYFU", DEV, False),
        "FROZEN": ("DAFU", EVAL1, True), "STD": (None, None, True),
        "FULL2": ("LQYFU", DEV2, True), "NOREV2": ("LQFU", DEV2, True), "MEMOFF2": ("LQYFU", DEV2, False),
        "AR1": ("LVYFU", DEV2, True),
        "DIAG3": ("LQYFU", "/home/claude/neumann/deploy/neumann_worker_ar3diag", True)}


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "ar1_public", name + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


class T:
    def __init__(self, name, domain, generation, fn, form="regular", fit=None, hidden=None, meta=None):
        self.name, self.domain, self.generation, self.function, self.form = name, domain, generation, fn, form
        self._fit, self._hidden, self.meta = fit, hidden, meta or {}


def public_tasks(which):
    m = load({"eval1": "eval1_cases", "probe": "probe_cases", "attention": "attention_cases", "memory": "memory_cases"}[which])
    out = []
    for t in m.TASKS:
        name = getattr(t, "name", f"{t.domain}{t.generation}")
        out.append(T(name, t.domain, t.generation, t.function, getattr(t, "form", "regular"),
                     fit=lambda t=t: m.initial(t), hidden=lambda ex, t=t: m.hidden(t, ex)))
    return out


def family_tasks(fam):
    if fam in ("E1", "E2"):
        return family2_tasks({"E1": "D1", "E2": "D2"}[fam])
    data = json.load(open(os.path.join(HERE, "results/L3/ar1/families.json")))["families"][fam]
    dom = data["domain"]; loop3.set_dom(dom)
    out = []
    for i, L in enumerate(data["lineages"]):
        T1, t2, t3 = (X_lit(L[k]) for k in ("T1", "t2", "t3"))
        f1 = lambda x, T1=T1: loop2.safe(T1, x, [])
        f2 = lambda x, f1=f1, t2=t2: (lambda v: None if v is None else ev2(t2, x, v))(f1(x))
        f3 = lambda x, f2=f2, t3=t3: (lambda v: None if v is None else ev2(t3, x, v))(f2(x))
        r = random.Random(f"AR1-hidden/{fam}/{i}")
        hidden = FAM.inputs(dom, "hidden", r)
        for g, f in ((1, f1), (2, f2), (3, f3)):
            fit = [(tup(x), f(tup(x))) for x in L["fit"][str(g)]]
            out.append(T(f"{fam}-{i}-{L['label']}-g{g}", dom, g, f, fit=lambda fit=fit: fit,
                         hidden=lambda ex, hidden=hidden: [x for x in hidden if x not in ex],
                         meta={"lineage": i, "label": L["label"], "T1": L["T1"], "S1": L["S1"]}))
    return out


def family2_tasks(fam):
    """AR2 lineages (results/L3/ar2/families_<fam>.json); set names E1 (rel) / E2 (nat)"""
    data = json.load(open(os.path.join(HERE, f"results/L3/ar2/families_{fam}.json")))
    dom = data["domain"]; loop3.set_dom(dom)
    out = []
    for i, L in enumerate(data["lineages"]):
        T1, t2, t3 = (X_lit(L[k]) for k in ("T1", "t2", "t3"))
        f1 = lambda x, T1=T1: loop2.safe(T1, x, [])
        f2 = lambda x, f1=f1, t2=t2: (lambda v: None if v is None else ev2(t2, x, v))(f1(x))
        f3 = lambda x, f2=f2, t3=t3: (lambda v: None if v is None else ev2(t3, x, v))(f2(x))
        hidden = FAM.inputs(dom, "hidden", random.Random(f"AR2-hidden/{fam}/{i}"))
        for g, f in ((1, f1), (2, f2), (3, f3)):
            fit = [(tup(x), f(tup(x))) for x in L["fit"][str(g)]]
            out.append(T(f"{fam}-{i}-{L['type']}-g{g}", dom, g, f, fit=lambda fit=fit: fit,
                         hidden=lambda ex, hidden=hidden: [x for x in hidden if x not in ex],
                         meta={"lineage": i, "type": L["type"], "T1": L["T1"], "S1": L["S1"]}))
    return out


def X_lit(s):
    import l3s5_axiom as X
    return X._lit(s)


def ev2(t, x, r):
    import l3_learn as L
    return L.ev2(t, x, r)


def tup(v):
    return tuple(tup(a) for a in v) if isinstance(v, list) else v


def enc(v):
    return [enc(a) for a in v] if isinstance(v, (tuple, list)) else v


def std_pool(dom, fit):
    loop3.set_dom(dom)
    xs = [x for x, _ in fit]
    pool = sorted(set(C15.low(dom)) | set(K13.candidates(dom, xs)), key=repr)
    pool = [p for p in pool if p not in set(xs)]
    return random.Random(15).sample(pool, min(96, len(pool)))


LAST_ERR = [""]


def run_session(task, arm, library, cap):
    mode, deploy, _ = ARMS[arm]
    fit = task._fit()
    tid = "t" + str(abs(hash(("AR1", task.name))) % 10 ** 12)
    pub = {"domain": task.domain, "tasks": [{"id": tid, "fit": [[enc(x), enc(y)] for x, y in fit]}], "library": library,
           "query_cap": cap, "task_cpu": 24, "price": 0}
    if arm == "STD":
        if task.form != "regular":
            return fit, tid, {"records": {tid: {"spec": None, "status": "UNSUPPORTED(input/output format)"}}, "library": []}, [], 0.0
        pub["probe_pool"] = [enc(x) for x in std_pool(task.domain, fit)]
        cmd, cwd = [sys.executable, "-B", os.path.join(HERE, "ar1_public", "standards_memory.py")], HERE
    else:
        cmd, cwd = [sys.executable, "-B", "l3w_worker.py", mode], deploy
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    def limits():                                   # external OS limit (one task per session): CPU 25 s, memory 3 GiB
        resource.setrlimit(resource.RLIMIT_CPU, (25, 26))
        resource.setrlimit(resource.RLIMIT_AS, (3 * 2 ** 30, 3 * 2 ** 30))
    child = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             env=dict(os.environ, AR1_DEPLOY=EVAL1), preexec_fn=limits)
    child.stdin.write(json.dumps({"kind": "law-session", "public": pub}) + "\n"); child.stdin.flush()
    trace, report = [], None
    for line in child.stdout:
        msg = json.loads(line)
        if msg[0] == "result":
            report = msg[1]; break
        _, qid, raw = msg
        x = tup(raw)
        if qid != tid or len(trace) >= cap or task.form != "regular":
            report = {"defect": "query_protocol_violation"}; child.kill(); break
        try:
            y = task.function(x)
        except Exception:
            y = None
        trace.append((x, y))
        child.stdin.write(json.dumps(enc(y)) + "\n"); child.stdin.flush()
    child.stdin.close(); child.wait()
    err = child.stderr.read()[-1500:]
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = round((r1.ru_utime + r1.ru_stime) - (r0.ru_utime + r0.ru_stime), 3)
    if report is not None and "records" not in report:
        report = None
    if report is None:
        LAST_ERR[0] = err
    return fit, tid, report, trace, cpu


def score(task, spec, status, fit, trace):
    if status and status.startswith("UNSUPPORTED"):
        return "UNSUPPORTED", 0
    if status and status.startswith("UNKNOWN"):
        return "UNKNOWN", 0
    if spec is None:
        return "UNSOLVED", 0
    loop3.set_dom(task.domain)
    import l3s5_axiom as X
    X.COMPOSE = False
    if spec.get("form") == "STANDARD":
        return "UNSOLVED", 0
    pred = S7.predictor(S7._norm(spec))
    seen = {x for x, _ in fit} | {x for x, _ in trace}
    n = 0
    for x in task._hidden(seen):
        try:
            y = task.function(x)
        except Exception:
            y = None
        n += 1
        try:
            if pred(x) != y:
                return "WRONG", n
        except Exception:
            return "WRONG", n
    return "VERIFIED", n


def main(which, arm, outdir):
    os.makedirs(outdir, exist_ok=True)
    tasks = family_tasks(which) if which in ("D1", "D2", "E1", "E2") else public_tasks(which)
    bank, rows = {}, []
    for g in sorted({t.generation for t in tasks}):
        nxt = {}
        for t in [t for t in tasks if t.generation == g]:
            cap = 0 if (which in ("D1", "D2", "E1", "E2") and g == 1) else 16
            lib = bank.get(t.domain, []) if ARMS[arm][2] else []
            fit, tid, report, trace, cpu = run_session(t, arm, lib, cap)
            rec = (report or {}).get("records", {}).get(tid, {})
            t0 = time.process_time()
            verdict, checked = ("DEFECT", 0) if report is None else score(t, rec.get("spec"), rec.get("status"), fit, trace)
            vcpu = round(time.process_time() - t0, 3)
            returned = (report or {}).get("library", []) if t.form == "regular" else []
            nxt.setdefault(t.domain, []).extend(returned)
            row = {"set": which, "arm": arm, "name": t.name, "domain": t.domain, "generation": g, "verdict": verdict,
                   "checked": checked, "status": rec.get("status"), "spec": rec.get("spec"), "hypothesis": rec.get("hypothesis"),
                   "queries": len(trace), "worker_task_cpu": rec.get("cpu"), "process_cpu": cpu, "score_cpu": vcpu,
                   "revision": rec.get("revision"), "revision_candidates": rec.get("revision_candidates"),
                   "critique": [{k: c.get(k) for k in ("refuted", "queries", "cpu", "state")} for c in rec.get("critique") or []],
                   "library_in": len(lib), "library_out": len(returned), "ingest": ((report or {}).get("invention") or {}).get("ingest"),
                   "meta": t.meta, "cpu_budget_hit": rec.get("cpu_budget_hit", False),
                   "verify": rec.get("verify"), "pipeline_calls": rec.get("pipeline_calls"),
                   "calls": ((report or {}).get("invention") or {}).get("calls"),
                   "stderr_tail": LAST_ERR[0] if report is None else None}
            rows.append(row)
            print(which, arm, t.name, verdict, rec.get("status"), (rec.get("spec") or {}).get("form"), len(trace), cpu,
                  (rec.get("revision") or ""), flush=True)
        bank = nxt
    json.dump(rows, open(os.path.join(outdir, f"{which}_{arm}.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main(*sys.argv[1:4])
