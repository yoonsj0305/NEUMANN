"""Phase B: per-module evidence for the C29R correspondence table (static, read-only).
For each module of deploy/neumann_worker_ar43a: lines, in-engine imports (direct and closure), module-level state names,
state written by other modules, and call sites of each evaluation semantics measured in HB3
(per-node bound: l3_learn.ev2 / L.ev2; end-only bound: loop2.safe / ev_x / lc_eval; no bound: l3s4 ev / A.ev; raw: loop2.run).
Output: results/L3/phaseB/c29r_modules.json"""
import ast, os, re, json, collections
D = "/home/claude/neumann/deploy/neumann_worker_ar43a"
mods = sorted(f[:-3] for f in os.listdir(D) if f.endswith(".py"))
src = {m: open(os.path.join(D, m + ".py")).read() for m in mods}
imp, alias = {}, {}
for m in mods:
    t = ast.parse(src[m]); s = set(); al = {}
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name in mods:
                    s.add(a.name); al[a.asname or a.name] = a.name
        elif isinstance(n, ast.ImportFrom) and n.module in mods:
            s.add(n.module)
    imp[m], alias[m] = s, al
def closure(m):
    seen, st = set(), [m]
    while st:
        x = st.pop()
        if x not in seen:
            seen.add(x); st += imp[x]
    return seen - {m}
glob = {m: [n.targets[0].id for n in ast.parse(src[m]).body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)] for m in mods}
written = collections.defaultdict(collections.Counter)
for m in mods:
    for a, target in alias[m].items():
        for g in glob[target]:
            k = len(re.findall(rf"\b{re.escape(a)}\.{g}\s*(\[[^]\n]*\])?\s*(=|\+=|-=)[^=]|\b{re.escape(a)}\.{g}\.(update|clear|append|add|pop|setdefault)\(", src[m]))
            if k:
                written[target][f"{g}<-{m}"] += k
SEM = {"per_node(ev2)": r"\b(L\.ev2|l3_learn\.ev2|ev_xr)\(|\bev2\(", "end_only(safe/ev_x/lc_eval)": r"\b(loop2\.safe|safe|ev_x|lc_eval)\(",
       "no_bound(l3s4.ev)": r"\b(A\.ev|l3s4_axiom\.ev)\(|^\s*.*\bev\(t", "raw(loop2.run)": r"\bloop2\.run\(|\brun\(prog"}
out = {}
for m in mods:
    out[m] = {"lines": src[m].count("\n"), "imports": sorted(imp[m]), "closure_size": len(closure(m)),
              "closure_lines": sum(src[x].count("\n") for x in closure(m)), "state_names": len(glob[m]),
              "state_written_by_others": dict(written[m]),
              "semantics_call_sites": {k: len(re.findall(v, src[m], re.M)) for k, v in SEM.items()}}
json.dump(out, open("results/L3/phaseB/c29r_modules.json", "w"), indent=1)
for m, v in out.items():
    print(f"{m:16s} {v['lines']:5d} cl={v['closure_size']:2d}/{v['closure_lines']:5d} st={v['state_names']:2d} ext_w={sum(v['state_written_by_others'].values()):2d} sem={ {k[:8]:c for k,c in v['semantics_call_sites'].items() if c} }")
