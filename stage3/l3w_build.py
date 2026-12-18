"""Build the frozen deployment of the unified worker (directive 2026-12-12: remove family names, task generators,
reference functions and evaluation-data dependencies from the worker; fix the deployment hash).
Every engine module is rewritten through the AST (comments and docstrings dropped, `__main__` blocks dropped);
module-level data that names families or reads result files is replaced by empty values; the suite keeps only the
substrate (operations, domain specs), and its task generator / family table / split are removed. The build then
checks that no family name and no result path occurs in the deployment, and writes a SHA-256 manifest.
Usage: python3 l3w_build.py OUTDIR"""
import ast, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULES = ["loop2", "loop3", "loop3_dev", "loop3_suite", "l3_learn", "l3_m0", "l3_search",
           "l3s4_axiom", "l3s5_axiom", "l3s6_axiom", "l3s7_axiom", "l3s8_axiom", "l3s11_axiom", "l3s12_axiom",
           "l3s13_axiom", "l3s13_scope", "l3s14_axiom", "l3s15_axiom", "l3s16_axiom", "l3s17_axiom", "l3s18_axiom", "l3ar_axiom", "l3ar4_ss", "l3struct", "l3facts", "l3equiv", "l3invgen", "l3invgen2", "l3bidir2", "l3laws_data", "l3know", "l3invent", "l3transfer", "l3substrate", "l3w_worker"]
EMPTY = {("loop3_suite", "FAMILIES"): "{}", ("l3s4_axiom", "FAMS"): "[]", ("l3s5_axiom", "COMMIT"): "''",
         ("l3s6_axiom", "MAN"): "{'dev': []}", ("l3s7_axiom", "MAN"): "{'dev': [], 'eval_sealed': []}"}
DROP_DEFS = {"loop3_suite": {"split", "families", "make_task"}}
SPLITS_STUB = ("def guard(*a, **k):\n    raise PermissionError('closed discovery boundary: no family lists in the worker')\n"
               "def split(*a, **k):\n    raise PermissionError('closed discovery boundary')\n")


class Strip(ast.NodeTransformer):
    def _doc(self, node):
        b = node.body
        if b and isinstance(b[0], ast.Expr) and isinstance(getattr(b[0], "value", None), ast.Constant) and isinstance(b[0].value.value, str):
            node.body = b[1:] or [ast.Pass()]
        return node

    def visit_FunctionDef(self, node):
        self.generic_visit(node); return self._doc(node)

    def visit_ClassDef(self, node):
        self.generic_visit(node); return self._doc(node)


def build(mod, out):
    src = open(os.path.join(HERE, mod + ".py")).read()
    tree = ast.parse(src)
    tree = Strip().visit(tree)
    tree = Strip()._doc(tree)
    body = []
    for node in tree.body:
        if isinstance(node, ast.If) and "__main__" in ast.unparse(node.test):
            continue
        if isinstance(node, ast.FunctionDef) and node.name in DROP_DEFS.get(mod, ()):
            continue
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and (mod, node.targets[0].id) in EMPTY:
            node = ast.parse(f"{node.targets[0].id} = {EMPTY[(mod, node.targets[0].id)]}").body[0]
        body.append(node)
    tree.body = body
    text = ast.unparse(ast.fix_missing_locations(tree)) + "\n"
    if mod == "l3w_worker":       # the worker's own boundary self-test names a result path; drop the self-test
        text = text.split("if __name__")[0]
        text += "if __name__ == '__main__':\n    main()\n"
    open(os.path.join(out, mod + ".py"), "w").write(text)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for m in MODULES:
        build(m, out)
    open(os.path.join(out, "splits.py"), "w").write(SPLITS_STUB)
    man = json.load(open(os.path.join(HERE, "results/L3/FAMILY_MANIFEST.json")))
    names = sorted({f for k in ("dev", "eval_sealed", "disqualified") for _, f in man[k]})
    hits = []
    for fn in sorted(os.listdir(out)):
        if not fn.endswith(".py"):
            continue
        text = open(os.path.join(out, fn)).read()
        hits += [(fn, n) for n in names if re.search(r"\b" + re.escape(n) + r"\b", text)]
        hits += [(fn, "results/") for _ in [0] if "results/" in text or "FAMILY_MANIFEST" in text or "SUITE_COMMIT" in text]
    files = {fn: hashlib.sha256(open(os.path.join(out, fn), "rb").read()).hexdigest() for fn in sorted(os.listdir(out)) if fn.endswith(".py")}
    tree_hash = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    json.dump({"files": files, "deployment_sha256": tree_hash, "name_or_path_hits": hits}, open(os.path.join(out, "DEPLOYMENT.json"), "w"), indent=1)
    print("files", len(files), "hits", hits, "sha256", tree_hash)
    if os.environ.get("PYC"):                       # AR30: ship the compiled bytecode (sources and their hash unchanged)
        import compileall, platform, time as _t
        t0 = _t.process_time()
        compileall.compile_dir(out, quiet=1)
        cc = _t.process_time() - t0
        pyc = {fn: hashlib.sha256(open(os.path.join(out, "__pycache__", fn), "rb").read()).hexdigest()
               for fn in sorted(os.listdir(os.path.join(out, "__pycache__")))}
        man = json.load(open(os.path.join(out, "DEPLOYMENT.json")))
        man.update(bytecode={"python": platform.python_version(), "implementation": sys.implementation.cache_tag,
                             "compile_cpu_s": round(cc, 3), "files": pyc})       # AR31: integrity + one-time compile cost
        json.dump(man, open(os.path.join(out, "DEPLOYMENT.json"), "w"), indent=1)
        print("bytecode compiled", round(cc, 3), "s", platform.python_version())


if __name__ == "__main__":
    main()
