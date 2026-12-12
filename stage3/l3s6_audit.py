"""SR6 integrity audit (directive 2026-12-11 11:48, step 2). Mechanical, re-runnable by anyone.
  static  : every family name (dev, sealed, disqualified) in every repository module the SR6 engine loads, with the
            enclosing function and whether that function is reachable from the engine (it is called during a run).
  dynamic : the engine (arm E2) is run on the dev list with
            - l3s4_axiom.FAMS (the G8 hit) replaced by an object that raises on any access,
            - S.FAMILIES wrapped so that every family whose reference is fetched is logged,
            - builtins.open hooked so that every file the run opens is logged,
            - sys.monitoring records every repository function called (first entry of each code object);
            the resulting law systems must be identical to the recorded E2 run.
Usage: python3 l3s6_audit.py static | dynamic DOM"""
import ast, builtins, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/sr6_audit")
os.makedirs(OUT, exist_ok=True)
MAN = json.load(open(os.path.join(HERE, "results/L3/FAMILY_MANIFEST.json")))
NAMES = sorted({f for _, f in MAN["dev"]} | {f for _, f in MAN["eval_sealed"]} | {f for _, f in MAN["disqualified"]})


def repo_modules():
    import l3s6_axiom  # noqa: F401  (loads the engine and everything it imports)
    out = {}
    for name, m in list(sys.modules.items()):
        f = getattr(m, "__file__", None)
        if f and os.path.abspath(f).startswith(HERE) and f.endswith(".py"):
            out[name] = os.path.abspath(f)
    return out


def enclosing(tree):
    """line -> enclosing qualified function name ('<module>' / '<__main__>' for top level)"""
    spans = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            spans.append((node.lineno, node.end_lineno, node.name))
        if isinstance(node, ast.If) and "__main__" in ast.unparse(node.test):
            spans.append((node.lineno, node.end_lineno, "<__main__>"))
    def f(line):
        best = None
        for a, b, n in spans:
            if a <= line <= b and (best is None or a >= best[0]):
                best = (a, b, n)
        return best[2] if best else "<module>"
    return f


def static():
    mods = repo_modules()
    hits = []
    for name, path in sorted(mods.items()):
        src = open(path).read()
        enc = enclosing(ast.parse(src))
        for i, line in enumerate(src.splitlines(), 1):
            for fam in NAMES:
                if re.search(r"\b" + re.escape(fam) + r"\b", line):
                    hits.append({"module": name, "line": i, "family": fam, "in": enc(i), "text": line.strip()[:120]})
    json.dump({"modules": mods, "hits": hits}, open(f"{OUT}/static.json", "w"), indent=1)
    print(len(mods), "modules;", len(hits), "family-name occurrences")
    for h in hits:
        print(h["module"], h["line"], h["in"], h["family"])


class Poison(list):
    def _boom(self, *a, **k):
        raise RuntimeError("AUDIT: l3s4_axiom.FAMS was read by the engine")
    __iter__ = __getitem__ = __len__ = __contains__ = __repr__ = __bool__ = index = count = _boom


class Logged(dict):
    def __init__(self, d, dom, log):
        super().__init__(d); self.dom, self.log = dom, log
    def __getitem__(self, k):
        self.log.add((self.dom, k)); return super().__getitem__(k)


def dynamic(dom):
    import loop3_suite as S, l3s4_axiom as A, l3s6_axiom as Z
    A.FAMS = Poison()
    fetched = set()
    for d in list(S.FAMILIES):
        S.FAMILIES[d] = Logged(S.FAMILIES[d], d, fetched)
    opened = []
    real_open = builtins.open
    def hooked(file, *a, **k):
        opened.append(os.path.relpath(os.path.abspath(str(file)), HERE)); return real_open(file, *a, **k)
    builtins.open = hooked
    called = set()
    M = sys.monitoring                      # PY_START once per code object (setprofile was ~10x slower)
    TOOL = M.PROFILER_ID
    M.use_tool_id(TOOL, "sr6-audit")
    def on_start(code, offset):
        if code.co_filename.startswith(HERE):
            called.add((os.path.basename(code.co_filename), code.co_name))
        return M.DISABLE
    M.register_callback(TOOL, M.events.PY_START, on_start)
    M.set_events(TOOL, M.events.PY_START)
    out = f"{OUT}/E2_{dom}_audit.json"
    try:
        Z.run("E2", dom, out)
    finally:
        M.set_events(TOOL, 0); M.free_tool_id(TOOL); builtins.open = real_open
    new = json.load(real_open(out))["results"]
    old = json.load(real_open(os.path.join(HERE, f"results/L3/sr6/runs/E2_{dom}.json")))["results"]
    same = sorted(k for k in old if json.dumps(old[k]["spec"], sort_keys=True) == json.dumps(new[k]["spec"], sort_keys=True))
    dev = {tuple(p) for p in MAN["dev"]}
    rep = {"domain": dom, "n_attempts": len(old), "identical_specs": len(same),
           "differing": sorted(set(old) - set(same)),
           "families_fetched": sorted(map(list, fetched)),
           "fetched_outside_dev": sorted(map(list, {p for p in fetched if p not in dev})),
           "files_opened": sorted(set(opened)),
           "functions_called": sorted(map(list, called)),
           "FAMS_read": False}
    json.dump(rep, real_open(f"{OUT}/dynamic_{dom}.json", "w"), indent=1)
    print(dom, "identical", len(same), "/", len(old), "| outside dev", rep["fetched_outside_dev"], "| files", rep["files_opened"])


if __name__ == "__main__":
    os.chdir(HERE)
    static() if sys.argv[1] == "static" else dynamic(sys.argv[2])
