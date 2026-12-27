"""C10 integrity launcher (copy of test_i5_launch.py): same records as the bare worker with the C10 options, and refusal on any mismatch."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
import l3ar_harness as H

I5 = "/home/claude/neumann/deploy/neumann_worker_ar10a"
OPTS = json.load(open(os.path.join(HERE, "results/L3/ar10/C10_OPTS.json")))


def run(cmd, cwd, task, ar3=None):
    fit = task._fit()
    pub = {"domain": task.domain, "tasks": [{"id": "t1", "fit": [[H.enc(x), H.enc(y)] for x, y in fit]}], "library": [],
           "query_cap": 16, "task_cpu": 24, "price": 0}
    if ar3 is not None:
        pub["ar3"] = ar3
    p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p.stdin.write(json.dumps({"kind": "law-session", "public": pub}) + "\n"); p.stdin.flush()
    out = None
    for line in p.stdout:
        m = json.loads(line)
        if m[0] in ("result", "integrity-error"):
            out = m; break
        p.stdin.write(json.dumps(H.enc(task.function(H.tup(m[2])))) + "\n"); p.stdin.flush()
    p.stdin.close(); p.wait(timeout=120)
    return out, p.returncode


def tasks():
    return [t for t in H.public_tasks("memory") if t.form == "regular"][:3]


def test_same_records_as_bare_worker():
    for t in tasks():
        a, _ = run([sys.executable, "-B", "l3w_worker.py", "LQYFU"], I5, t, ar3=OPTS)
        b, rc = run([sys.executable, "-B", os.path.join(HERE, "c10_launch.py"), I5, "LQYFU"], HERE, t)
        assert rc == 0 and b[0] == "result"
        ra, rb = a[1]["records"]["t1"], b[1]["records"]["t1"]
        for k in ("spec", "status", "queries"):
            assert ra[k] == rb[k], (t.name, k)
        assert b[1]["run_identity"]["deployment_sha256"].startswith("04deeec7")


def test_refuses_mismatch():
    t = tasks()[0]
    m, rc = run([sys.executable, "-B", os.path.join(HERE, "c10_launch.py"), "/home/claude/neumann/deploy/neumann_worker_ar5a", "LQYFU"], HERE, t)
    assert m[0] == "integrity-error" and rc == 3
    m, rc = run([sys.executable, "-B", os.path.join(HERE, "c10_launch.py"), I5, "LQFU"], HERE, t)
    assert m[0] == "integrity-error" and rc == 3
    m, rc = run([sys.executable, "-B", os.path.join(HERE, "c10_launch.py"), I5, "LQYFU"], HERE, t, ar3=dict(OPTS, probe=0))
    assert m[0] == "integrity-error" and rc == 3
