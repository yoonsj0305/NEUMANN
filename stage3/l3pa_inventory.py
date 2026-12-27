"""Phase A static inventory (read-only): size, module-level state, cross-module state writes, evaluator/enumerator
definitions, import closure. Engines are read, never modified. Output: results/L3/phaseA/inventory.json"""
import ast, os, re, json, collections
ROOT = "/home/claude/neumann"
ENGINES = {"C29R (deploy ar43a)": f"{ROOT}/deploy/neumann_worker_ar43a", "stage3 (AR line)": f"{ROOT}/stage3"}
EVAL = re.compile(r"^(ev|ev2|ev_x|ev_xr|_run|run_st|run_fold|lc_eval|ap|_apply|apply|fix_eval|step|evaluate)$")
ENUM = re.compile(r"(enum|bank|bottom_up|terms|fragments|combinators|candidates|syntactic|_gen_terms|subtrees|mdl_candidates|fold)$")
def scan(d, only=None):
    out = {"modules": 0, "lines": 0, "module_names": 0, "upper_globals": 0, "evaluators": [], "enumerators": [], "cross_writes": collections.Counter()}
    files = [f for f in os.listdir(d) if f.endswith(".py") and (only is None or f[:-3] in only)]
    for f in files:
        src = open(os.path.join(d, f)).read()
        try:
            t = ast.parse(src)
        except SyntaxError:
            continue
        out["modules"] += 1; out["lines"] += src.count("\n")
        names = [n.targets[0].id for n in t.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)]
        out["module_names"] += len(names); out["upper_globals"] += sum(1 for x in names if x.isupper())
        for n in ast.walk(t):
            if isinstance(n, ast.FunctionDef):
                if EVAL.match(n.name):
                    out["evaluators"].append(f"{f[:-3]}.{n.name}")
                if ENUM.search(n.name) and not n.name.startswith("test"):
                    out["enumerators"].append(f"{f[:-3]}.{n.name}")
        for m in re.finditer(r"\b([A-Za-z_0-9]+)\.([A-Z][A-Z_0-9]{1,})\s*(\[[^]\n]*\])?\s*(=|\+=|-=)[^=]|\b([A-Za-z_0-9]+)\.([A-Z][A-Z_0-9]{1,})\.(update|clear|append|add|pop|setdefault)\(", src):
            out["cross_writes"][f"{m.group(1) or m.group(5)}.{m.group(2) or m.group(6)}"] += 1
    out["cross_writes_total"] = sum(out["cross_writes"].values()); out["cross_write_targets"] = len(out["cross_writes"])
    out["cross_writes"] = dict(out["cross_writes"].most_common(40))
    return out
def closure(d, root):
    files = {f[:-3] for f in os.listdir(d) if f.endswith(".py")}
    imp = {}
    for m in files:
        try:
            t = ast.parse(open(os.path.join(d, m + ".py")).read())
        except SyntaxError:
            continue
        s = set()
        for n in ast.walk(t):
            if isinstance(n, ast.Import):
                s |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module:
                s.add(n.module.split(".")[0])
        imp[m] = s & files
    seen, st = set(), [root]
    while st:
        x = st.pop()
        if x not in seen:
            seen.add(x); st += imp.get(x, ())
    return sorted(seen)
res = {"C29R (deploy ar43a)": scan(ENGINES["C29R (deploy ar43a)"])}
s3 = ENGINES["stage3 (AR line)"]
res["stage3 all files"] = {k: v for k, v in scan(s3).items() if k in ("modules", "lines", "module_names", "upper_globals", "cross_writes_total", "cross_write_targets")}
for root in ("l3p1", "l3p2", "l3lst", "l3m54", "l3f55"):
    c = closure(s3, root)
    sc = scan(s3, set(c))
    res[f"import closure of {root}"] = {"modules": len(c), "lines": sc["lines"], "evaluators": sc["evaluators"], "enumerators": sc["enumerators"][:30]}
json.dump(res, open(f"{s3}/results/L3/phaseA/inventory.json", "w"), indent=1)
for k, v in res.items():
    print(k, {a: (len(b) if isinstance(b, list) else b) for a, b in v.items() if a != "cross_writes"})
