"""AR1 local harness (evaluator side). One task per session; generation g gets the libraries returned in generation
g-1 of the same domain (only what workers returned: no evaluator memory edits). Scoring on hidden inputs.
Usage: python3 l3ar_harness.py SET ARM OUTDIR
  SET: eval1 | probe | attention | memory | D1 | D2      ARM: FULL | NOREV | MEMOFF | FROZEN | STD"""
import hashlib, importlib.util, json, os, random, resource, subprocess, sys, time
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
DEV3 = os.environ.get("AR3_DEV", "/home/claude/neumann/deploy/neumann_worker_ar3")   # AR3: deployment for the AR3 arms
AR3_OPTS = {"A0": {}, "A0F": {}, "B1": {"reuse": True}, "B2": {"reuse": True, "streams": True},
            "CS": {"reuse": True, "scope_dedup": True}, "CX": {"reuse": True, "exhaustive": True},
            "DR2": {"reuse": True, "reserve": 2}, "DR4": {"reuse": True, "reserve": 4}, "DR8": {"reuse": True, "reserve": 8},
            "DA": {"reuse": True, "adaptive": True},
            "ET": {"reuse": True, "triggers": True}, "ETNOREV": {"reuse": True, "triggers": True},
            "ETMEMOFF": {"reuse": True, "triggers": True}}
AR3_OPTS.update({"DBG0": {"debug": True}, "DBG1": {"reuse": True, "debug": True}, "DBG2": {"reuse": True, "streams": True, "debug": True}})
# AR3 runs after the two harness/budget fixes (deterministic ids, setup charged to the budget): suffix G.
# c, d, e arms on the B2 base (reuse + shared streams); amendment 1 picks the base after gate b.
_B2 = {"reuse": True, "streams": True}
AR3_OPTS.update({"A0G": {}, "B1G": {"reuse": True}, "B2G": dict(_B2),
                 "CSG": dict(_B2, scope_dedup=True), "CXG": dict(_B2, exhaustive=True),
                 "DR2G": dict(_B2, reserve=2), "DR4G": dict(_B2, reserve=4), "DR8G": dict(_B2, reserve=8),
                 "DAG": dict(_B2, adaptive=True),
                 "ETG": dict(_B2, triggers=True), "ETNOREVG": dict(_B2, triggers=True), "ETMEMOFFG": dict(_B2, triggers=True)})
# AR4 B: semantic-space substrate arms (deployment AR3_DEV = the AR4 deployment); base = AR3 B2 + reserve 4
_SS = dict(_B2, reserve=4, ss=True, pool=8)
AR3_OPTS.update({"SS": dict(_SS), "SSE": dict(_SS, evidence=True)})
_R3 = dict(_SS, lazy_k=True, ss_revise=True)              # AR4 candidate SSR3
AR3_OPTS.update({"BASE5": dict(_R3), "SS5": dict(_R3, probe=4, semantic=True), "SS5S": dict(_R3, probe=4, semantic=True, single_rule=True),
                 "GD1": dict(_R3, goal=True), "L1G": dict(_R3, lawmemo=True),
                 "SS6": dict(_R3, goal=True, probe=4, semantic=True, low_first=True)})
_I5 = dict(_R3, goal=True, probe=4, semantic=True, low_first=True)      # AR5 integrated candidate (= SS6 options)
AR3_OPTS.update({"BASE6": dict(_I5), "FM": dict(_I5, fail_memo=True)})
_I7 = dict(_I5, evidence_all=True)                                     # AR7 P0: evidence integrity
AR3_OPTS.update({"BASE7": dict(_I5), "I7E": dict(_I7), "I7PU": dict(_I7, probe_untested=True), "I7LC": dict(_I7, lazy_chain=True),
                 "I7NR": dict(_I7, no_research=True)})
_I7b = dict(_I7, evidence_k=True)                                      # AR7 P0 second iteration
AR3_OPTS.update({"I7E2": dict(_I7b), "I7LC2": dict(_I7b, lazy_chain=True)})
_I7c = dict(_I7b, const_semantic=True)                                 # AR7 P0-2: semantic restoration of invented constants
AR3_OPTS.update({"I7E3": dict(_I7c), "I7LC3": dict(_I7c, lazy_chain=True)})
AR3_OPTS.update({"I7E4": dict(_I7c), "I7LC4": dict(_I7c, lazy_chain=True)})      # same options, fixed K-waiting trigger
_I7F = dict(_I7c, lazy_chain=True)                                     # AR7 integrated candidate (= I7LC4 options)
_I7FN = {k: v for k, v in _I7F.items() if k != "ss_revise"}
AR3_OPTS.update({"I7NOREV": _I7FN, "I7MEMOFF": dict(_I7FN)})     # AR6: I5 rerun / + monotone failure memory
_A8 = dict(_I7c, consts_snapshot=True)                                 # AR8 A: evidence integrity + constant value, I5 chain policy
AR3_OPTS.update({"BASE8": dict(_I5), "A8": dict(_A8), "C8M": dict(_A8, chain_gate=True), "D8G": dict(_A8, gate_all=True), "V8": dict(_A8, gate_all=True, chain_virtual=True),
                 "V8B": dict(_A8, gate_all=True, chain_virtual=True, virtual_rank=True)})
_I8 = dict(_A8, gate_all=True, chain_virtual=True, virtual_rank=True, guard_lazy=True)   # AR8 integrated candidate
_I8N = {k: v for k, v in _I8.items() if k != "ss_revise"}
AR3_OPTS.update({"I8": dict(_I8), "I8NOREV": _I8N, "I8MEMOFF": dict(_I8N)})
_A9 = dict(_I8, k_screen=True)                                          # AR9 A-H1
_C10 = dict(_A9, lc=True)                                                # AR10 C: acquired laws as composable operations
AR3_OPTS.update({"BASE10": dict(_A9), "C10": dict(_C10), "M10": dict(_C10), "C10NOREV": {k: v for k, v in _C10.items() if k != "ss_revise"},
                 "C10MEMOFF": {k: v for k, v in _C10.items() if k != "ss_revise"}})
MACRO = ("M10",)
AR3_OPTS.update({"B11": dict(_C10, strategy=True), "F11": dict(_C10, fixed_lc_first=True), "RIP0": dict(_C10, lc_ripple=False),
                 "C11": dict(_C10)})
AR3_OPTS.update({"X12": dict(_C10, ablate=["L1", "L3", "L4r", "L4x", "K", "C2"])})   # AR12 A2: exact fragments only
AR3_OPTS.update({"F15": dict(_C10, ripple_recursive=True, epistemic_labels=True, domain_guard=True),
                 "F15OFF": dict(_C10),                                    # AR15 fix candidate vs C10 options, same deployment
                 "Q15": dict(_C10, ripple_recursive=True, epistemic_labels=True, domain_guard=True, quarantine_hyp=True),
                 "Z15": dict(_C10, trace=True)})          # AR15 P0-B pair; W15 (c2_witness) removed in AR16 (verdict 4)
_C16 = dict(_C10, ripple_recursive=True, domain_guard=True, epistemic_labels=True)   # AR16 baseline (verdict 3)
AR3_OPTS.update({"C16": dict(_C16)})
AR3_OPTS.update({"C21FB": dict(_C16, struct="fallback"), "C21FIRST": dict(_C16, struct="first")})   # AR21 integration
AR3_OPTS.update({"C21P": dict(_C16, struct="fallback"), "C22": dict(_C16, struct="scoped")})            # AR22
AR3_OPTS.update({"C23": dict(_C16, struct="evidence")})                                                  # AR23
AR3_OPTS.update({"C24": dict(_C16, struct="unified")})                                                   # AR24
AR3_OPTS.update({"C24B": dict(_C16, struct="unified", unit_base=True)})                                  # AR24b fix
AR3_OPTS.update({"C25": dict(_C16, struct="unified25", unit_base=True, gate=True),                    # AR25 A-D
                 "C25S": dict(_C16, struct="unified25", unit_base=True, gate=True, domain_strict=True)})
AR3_OPTS.update({"C26L": dict(_C16, struct="unified25", unit_base=True, gate=True, knowledge_forms="construct"),   # AR26
                 "C26F": dict(_C16, struct="unified", unit_base=True, gate=True, knowledge_forms="construct"),
                 "C26F0": dict(_C16, struct="unified", unit_base=True, gate=True),
                 "C26A": dict(_C16, struct="unified", unit_base=True, gate=True, knowledge_forms="any")})
AR3_OPTS.update({"C27A": dict(_C16, struct="unified", unit_base=True, gate=True, knowledge_forms="any_lazy")})   # AR27
AR3_OPTS.update({"C28": dict(_C16, struct="unified", unit_base=True, gate=True, knowledge_forms="any_lazy", inexpr=True)})  # AR28
_C29 = dict(_C16, struct="unified", unit_base=True, gate=True, knowledge_forms="any_lazy", inexpr=True)          # AR29
AR3_OPTS.update({"C29": dict(_C29, struct_registry=True, struct_feasibility=True, active_witness=True),
                 "C29R": dict(_C29, struct_registry=True)})
AR3_OPTS.update({"C30": dict(_C29, struct_registry=True, fact_memo=True, consts_proof=True)})            # AR30
_C29R = AR3_OPTS["C29R"]                                                                                   # AR31
AR3_OPTS.update({"C31": dict(_C29R, reassess=True, consts_bound=True), "C31E": dict(_C29R, reassess=True),
                 "C31K": dict(_C29R, consts_bound=True)})
AR3_OPTS.update({"C38": dict(_C29R, bidir=True, bidir_down=3)})                                        # AR38
AR3_OPTS.update({"C39": dict(_C29R, bidir=True, bidir_down=3, bidir_gate_fix=True),                      # AR39 P0
                 "C39F": dict(_C29R, bidir=True, bidir_down=3, bidir_gate_fix=True, bidir_only_if_empty=True)})   # P1
AR3_OPTS.update({"C40": dict(_C29R, bidir=True, bidir_down=3, bidir_gate_fix=True, maintain=True)})        # AR40
AR3_OPTS["C40b"] = dict(AR3_OPTS["C40"], ripple_keep_undetermined=True)                                        # AR40b
AR3_OPTS["C40c"] = dict(AR3_OPTS["C40b"], ripple_keep_supported=True)                                          # AR40c
AR3_OPTS["C40cM0"] = dict(AR3_OPTS["C40c"], maintain=False)                                                    # AR41 control: no maintenance
AR3_OPTS["C42"] = dict(AR3_OPTS["C40c"], know42=True)                                                          # AR42
AR3_OPTS["C42M0"] = dict(AR3_OPTS["C42"], maintain=False)                                                      # AR42 control
AR3_OPTS["C42b"] = dict(AR3_OPTS["C42"], keep_structures=True)                                                 # AR42b
AR3_OPTS["C42bM0"] = dict(AR3_OPTS["C42b"], maintain=False)                                                    # AR42b control
AR3_OPTS["C43"] = dict(AR3_OPTS["C42b"], coexist=True)                                                         # AR43 P0
AR3_OPTS["C43Q"] = dict(AR3_OPTS["C43"], target_query=True, target_query_max=2)                                # AR43 P0
AR3_OPTS["C43L"] = dict(AR3_OPTS["C42b"], lc_fair=True)                                                        # AR43 P1
AR3_OPTS["C43QL"] = dict(AR3_OPTS["C43Q"], lc_fair=True)                                                       # AR43 P0+P1
AR3_OPTS["C43NL"] = dict(AR3_OPTS["C43"], lc_fair=True)                                                        # AR44: no re-query access
AR3_OPTS["C44S"] = dict(AR3_OPTS["C43QL"], share_obs=True)                                                     # AR44: shared evidence
_V = dict(lib_dedup=True, lib_stage=True)                                                                      # AR45 search view
AR3_OPTS["N45"] = dict(AR3_OPTS["C43NL"], **_V)                                     # no discrimination
AR3_OPTS["D45"] = dict(AR3_OPTS["C43QL"], **_V)                                     # discrimination during the solve
AR3_OPTS["DS45"] = dict(AR3_OPTS["C44S"], **_V)                                     # during + shared evidence
AR3_OPTS["AS45"] = dict(AR3_OPTS["C44S"], target_mode="after", **_V)                # after the solve, leftover queries + shared
AR3_OPTS["DS45b"] = dict(AR3_OPTS["DS45"], reuse_presolve=True)                     # AR45b
AR3_OPTS["AS45b"] = dict(AR3_OPTS["AS45"], reuse_presolve=True)                     # AR45b
for _a, _b in (("N45c", "N45"), ("D45c", "D45"), ("DS45c", "DS45b"), ("AS45c", "AS45b")):   # AR45c: C1 staging too
    AR3_OPTS[_a] = dict(AR3_OPTS[_b], c1_stage=True)
AR3_OPTS["M46"] = dict(AR3_OPTS["AS45c"], memo=True)                                # AR46 dev
AR3_OPTS["L46"] = dict(AR3_OPTS["M46"], bidir_only_if_empty=True)                   # AR46 dev: lazy preimage search
AR3_OPTS["R46"] = dict(AR3_OPTS["M46"], bidir_rival_need=True)                      # AR46: preimage search only when no rival
_46 = dict(memo=True, bidir_rival_need=True, open_claims=True)
AR3_OPTS["A46n"] = dict(AR3_OPTS["AS45c"], **_46)                                   # AR46 without abstention
AR3_OPTS["A46"] = dict(AR3_OPTS["A46n"], abstain_tie=True)                          # AR46 main
AR3_OPTS["N46"] = dict(AR3_OPTS["N45c"], **_46)                                     # AR46 no discrimination (no abstention)
for _a, _b in (("A46nMOFF", "A46n"), ("C29RMOFF", "C29R")):                         # AR47 diagnosis: no accumulated knowledge
    AR3_OPTS[_a] = dict(AR3_OPTS[_b])
PERSIST_DISK = {"C29", "C29R", "C30", "C31", "C31E", "C31K", "C38", "C39", "C39F", "C40", "C40b", "C40c", "C40cM0", "C42", "C42M0", "C42b", "C42bM0", "C43", "C43Q", "C43L", "C43QL", "C43NL", "C44S", "N45", "D45", "DS45", "AS45", "DS45b", "AS45b", "N45c", "D45c", "DS45c", "AS45c", "M46", "L46", "R46", "A46n", "A46", "N46", "A46nMOFF", "C29RMOFF"}      # AR29: structure knowledge kept across runs, keyed by its definition
AR3_OPTS.update({"D25K": dict(_C16, struct="scoped", diag_fact="keep", unit_base=True),                 # AR25 A diagnostics
                 "D25H": dict(_C16, struct="scoped", diag_fact="hide", unit_base=True)})

PERSIST_STRUCT = {"C21P", "C22", "C23", "C24", "C24B", "C25", "C25S", "C26L", "C26F", "C26F0", "C26A", "C27A", "C28", "C29", "C29R", "C30", "C31", "C31E", "C31K", "C38", "C39", "C39F", "C40", "C40b", "C40c", "C40cM0", "C42", "C42M0", "C42b", "C42bM0", "C43", "C43Q", "C43L", "C43QL", "C43NL", "C44S", "N45", "D45", "DS45", "AS45", "DS45b", "AS45b", "N45c", "D45c", "DS45c", "AS45c", "M46", "L46", "R46", "A46n", "A46", "N46", "A46nMOFF", "C29RMOFF"}     # AR22: structure knowledge acquired in a run is passed to every later session
AR3_OPTS.update({"Z14": dict(_C10, trace=True), "A14": dict(_C10, trace=True, absence_cert=True)})   # AR14 A
AR3_OPTS.update({"T13": dict(_C10, trace=True), "X13": dict(_C10, trace=True, ablate=["L1", "L3", "L4r", "L4x", "K", "C2"])})                  # AR11: C11 = C10 options on the ar11a deployment
_A9N = {k: v for k, v in _A9.items() if k != "ss_revise"}
AR3_OPTS.update({"BASE9": dict(_I8), "A9": dict(_A9), "A9NOREV": _A9N, "A9MEMOFF": dict(_A9N)})
_I5N = {k: v for k, v in _I5.items() if k != "ss_revise"}
AR3_OPTS.update({"I5NOREV": _I5N, "I5MEMOFF": dict(_I5N)})
AR3_OPTS.update({"SS4": dict(_SS, lazy_k=True, ss_revise=True, probe=4), "SS4NOREV": dict(_SS, lazy_k=True, probe=4),
                 "SS4MEMOFF": dict(_SS, lazy_k=True, probe=4),
                 "SS3": dict(_SS, lazy_k=True), "SSR3": dict(_SS, lazy_k=True, ss_revise=True),
                 "SSMEMOFF3": dict(_SS, lazy_k=True), "SS2": dict(_SS, targeted=True), "SSR": dict(_SS, ss_revise=True), "SSMEMOFF": dict(_SS)})
for _f in ("L1", "L3", "L4x", "K", "C2", "C1", "PROOF"):     # ablations of the SS candidate (L3 removes L3 and L4r)
    AR3_OPTS["SS-" + _f] = dict(_SS, ablate=["L3", "L4r"] if _f == "L3" else [_f])
_I = os.path.join(HERE, "results/L3/ar3/I_OPTS.json")       # AR3 f: integrated candidate, fixed by the adoption rule
if os.path.exists(_I):
    _io = json.load(open(_I))
    AR3_OPTS.update({"I": dict(_io), "INOREV": dict(_io), "IMEMOFF": dict(_io)})
for _a, _o in AR3_OPTS.items():
    ARMS[_a] = ("LQFU" if (_a.startswith("ETNOREV") or _a == "INOREV") else "LQYFU", DEV3, not (_a.startswith("ETMEMOFF") or _a in ("IMEMOFF", "SSMEMOFF", "SSMEMOFF3", "SS4MEMOFF", "I5MEMOFF", "I7MEMOFF", "I8MEMOFF", "A9MEMOFF", "C10MEMOFF")))
ARMS["STDINC"] = ARMS["STDG"] = ARMS["STDINCG"] = (None, None, True)
# AR4 A: incremental semantic space (l3ar4_iss.py), modules from the AR3 G deployment
ISS_OPTS = {"ISS8": {"m": 8}, "ISS16": {"m": 16}, "ISS32": {"m": 32}, "ISS96": {"m": 96}, "ISS16E": {"m": 16, "evidence": True}}
ISS_DEPLOY = "/home/claude/neumann/deploy/neumann_worker_ar3g"
for _a in ISS_OPTS:
    ARMS[_a] = (None, None, True)          # AR3 f: standard incremental synthesis + memory (l3ar3_stdinc.py)
MEM_LIMIT = 2 * 2 ** 30                    # AR3: external memory limit = the contract's 2 GiB (AR2 used 3 GiB)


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
    if fam in ("S1", "TC"):                          # AR10 C (l3ar10_lineages.py)
        import l3ar10_lineages as L10
        return L10.tasks_S1(T) if fam == "S1" else L10.tasks_TC(T)
    if fam in ("S19", "S19D", "OEIS53", "OEIS54", "F55R"):   # AR53 (l3ar53_lineages.py); AR54 new external block
        import l3ar53_lineages as L53
        return L53.tasks(T, fam)
    if fam in ("S18", "S18D"):                       # AR52 (l3ar50_lineages.py generator, 6 generations)
        import l3ar50_lineages as L50
        return L50.tasks(T, fam)
    if fam in ("S17", "S17D"):                       # AR51 (l3ar50_lineages.py generator, new seeds)
        import l3ar50_lineages as L50
        return L50.tasks(T, fam)
    if fam in ("S16", "S16D"):                       # AR50 (l3ar50_lineages.py)
        import l3ar50_lineages as L50
        return L50.tasks(T, fam)
    if fam in ("S15", "S15D"):                       # AR49 (l3ar49_lineages.py)
        import l3ar49_lineages as L49
        return L49.tasks(T, fam)
    if fam in ("S14", "S14D", "S14N"):               # AR48 (l3ar48_lineages.py)
        import l3ar48_lineages as L48
        return L48.tasks(T, fam)
    if fam in ("S13", "S13D"):                       # AR47 (l3ar47_lineages.py)
        import l3ar47_lineages as L47
        return L47.tasks(T, fam)
    if fam in ("S11", "S12", "S12B"):                # AR46 (l3ar46_lineages.py)
        import l3ar46_lineages as L46
        return L46.tasks(T, fam)
    if fam in ("S9", "S10", "S10B"):                 # AR45 (l3ar45_lineages.py)
        import l3ar45_lineages as L45
        return L45.tasks(T, fam)
    if fam in ("S7", "S8", "S8B"):                   # AR44 (l3ar44_lineages.py)
        import l3ar44_lineages as L44
        return L44.tasks(T, fam)
    if fam in ("S5", "S6", "S6B"):                   # AR42 (l3ar42_lineages.py)
        import l3ar42_lineages as L42
        return L42.tasks(T, fam)
    if fam == "S4":                                  # AR41 independent maintenance lineages (l3ar41_lineages.py)
        import l3ar41_lineages as L41
        return L41.tasks_S4(T)
    if fam == "S3N":                                 # AR40 new revision lineages (l3ar40_lineages.py)
        import l3ar40_lineages as L40
        return L40.tasks_S3N(T)
    if fam in ("S2", "S3"):                          # AR11 (l3ar11_lineages.py)
        import l3ar11_lineages as L11
        return L11.tasks_S2(T) if fam == "S2" else L11.tasks_S3(T)
    if fam in ("E1", "E2"):
        return family2_tasks({"E1": "D1", "E2": "D2"}[fam])
    if fam in ("R1", "R2"):
        return family3_tasks(fam)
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


def family3_tasks(fam):
    """AR4 C lineages (results/L3/ar4/families_<fam>.json): g2 = t2(x, T1(x)), g3 = t3(x, T1(x)); unneeded: plain laws"""
    data = json.load(open(os.path.join(HERE, f"results/L3/ar4/families_{fam}.json")))
    dom = data["domain"]; loop3.set_dom(dom)
    out = []
    for i, L in enumerate(data["lineages"]):
        T1, t2, t3 = (X_lit(L[k]) for k in ("T1", "t2", "t3"))
        f1 = lambda x, T1=T1: loop2.safe(T1, x, [])
        if L["type"] == "unneeded":
            f2 = lambda x, t2=t2: loop2.safe(t2, x, [])
            f3 = lambda x, t3=t3: loop2.safe(t3, x, [])
        else:
            f2 = lambda x, f1=f1, t2=t2: (lambda v: None if v is None else ev2(t2, x, v))(f1(x))
            f3 = lambda x, f1=f1, t3=t3: (lambda v: None if v is None else ev2(t3, x, v))(f1(x))
        hidden = FAM.inputs(dom, "hidden", random.Random(f"AR4-hidden/{fam}/{i}"))
        for g, f in ((1, f1), (2, f2), (3, f3)):
            fit = [(tup(x), f(tup(x))) for x in L["fit"][str(g)]]
            out.append(T(f"{fam}-{i}-{L['type']}-g{g}", dom, g, f, fit=lambda fit=fit: fit,
                         hidden=lambda ex, hidden=hidden: [x for x in hidden if x not in ex],
                         meta={"lineage": i, "type": L["type"], "T1": L["T1"], "H1": L["H1"]}))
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
RUN_OBS = []                                         # AR44: observations made in this run (tid, x, y)
DONE_TIDS = {}                                       # AR43: tasks already run in this harness process (tid -> task)
LAST_BOOT = [None]
LAST_RUSAGE = [{}]


def run_session(task, arm, library, cap, strategy=None):
    mode, deploy, _ = ARMS[arm]
    fit = task._fit()
    tid = "t" + str(int(hashlib.sha256(f"AR1|{task.name}".encode()).hexdigest(), 16) % 10 ** 12)   # AR3: deterministic (was str hash)
    pub = {"domain": task.domain, "tasks": [{"id": tid, "fit": [[enc(x), enc(y)] for x, y in fit]}], "library": library,
           "query_cap": cap, "task_cpu": 24, "price": 0}
    if arm in AR3_OPTS:
        pub["ar3"] = AR3_OPTS[arm]
        if AR3_OPTS[arm].get("share_obs"):           # AR44: the run's own earlier observations (task queries and
            pub["target_obs"] = [list(o) for o in RUN_OBS]   # target queries), same run only
    if arm in FOREIGN_SRC:                           # AR48: the transfer source (cross-domain, the engine's own laws)
        pub["foreign"] = foreign_for(arm)
    if strategy:                                     # AR11 B: the system's own strategy memory, relayed like the library
        pub["strategy"] = dict(strategy)
    if arm in ("M54", "M54S"):                       # AR54: the minimal engine (one principle), same protocol
        if task.form != "regular":
            return fit, tid, {"records": {tid: {"spec": None, "status": "UNSUPPORTED(input/output format)"}}, "library": []}, [], 0.0
        pub["probe_pool"] = [enc(x) for x in std_pool(task.domain, fit)]
        pub["m54"] = {"self": arm == "M54S"}
        cmd, cwd = [sys.executable, "-B", os.path.join(HERE, "l3m54.py")], HERE
    elif arm in ("STD", "STDINC", "STDG", "STDINCG") or arm in ISS_OPTS:
        if task.form != "regular":
            return fit, tid, {"records": {tid: {"spec": None, "status": "UNSUPPORTED(input/output format)"}}, "library": []}, [], 0.0
        pub["probe_pool"] = [enc(x) for x in std_pool(task.domain, fit)]
        cmd, cwd = [sys.executable, "-B", os.path.join(HERE, "ar1_public", "standards_memory.py") if arm in ("STD", "STDG")
                    else os.path.join(HERE, "l3ar4_iss.py") if arm in ISS_OPTS else os.path.join(HERE, "l3ar3_stdinc.py")], HERE
        if arm in ISS_OPTS:
            pub["iss"] = ISS_OPTS[arm]
    else:
        cmd, cwd = [sys.executable, "-B", "l3w_worker.py", mode], deploy
        if os.environ.get("AR3_PROFILE"):           # diagnosis only: profile the worker process
            cmd = ["py-spy", "record", "-r", "250", "-f", "raw", "-o", os.path.join(os.environ["AR3_PROFILE"], tid + ".txt"), "--",
                   sys.executable, "-B", "l3w_worker.py", mode]
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    def limits():                                   # external OS limit (one task per session): CPU 25 s, memory 3 GiB
        resource.setrlimit(resource.RLIMIT_CPU, (25, 26))
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT, MEM_LIMIT))
    child = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             env=dict(os.environ, AR1_DEPLOY=ISS_DEPLOY if arm in ISS_OPTS else EVAL1), preexec_fn=limits)
    child.stdin.write(json.dumps({"kind": "law-session", "public": pub}) + "\n"); child.stdin.flush()
    trace, report, tq = [], None, []
    for line in child.stdout:
        if not line.startswith("["):                # py-spy's own messages when profiling (diagnosis only)
            continue
        msg = json.loads(line)
        if msg[0] == "result":
            report = msg[1]; break
        _, qid, raw = msg
        x = tup(raw)
        if qid != tid and (AR3_OPTS.get(arm) or {}).get("target_query") and qid in DONE_TIDS and len(trace) + len(tq) < cap:
            try:                                     # AR43 P0: one observation on an earlier task (the target of a claim)
                y = DONE_TIDS[qid].function(x)
            except Exception:
                y = None
            tq.append([qid, raw, enc(y)])
            child.stdin.write(json.dumps(enc(y)) + "\n"); child.stdin.flush()
            continue
        if qid != tid or len(trace) + len(tq) >= cap or task.form != "regular":
            report = {"defect": "query_protocol_violation"}; child.kill(); break
        try:
            y = (task.meta.get("oracle") or task.function)(x)     # AR53: a task may answer queries on part of its domain only
        except Exception:
            y = None
        trace.append((x, y))
        child.stdin.write(json.dumps(enc(y)) + "\n"); child.stdin.flush()
    child.stdin.close()
    err = child.stderr.read()[-1500:]
    _, wst, ru = os.wait4(child.pid, 0)                # per-child usage (CPU, max RSS) and how it ended
    child.returncode = os.waitstatus_to_exitcode(wst)
    cpu = round(ru.ru_utime + ru.ru_stime, 3)
    LAST_RUSAGE[0] = {"maxrss_mb": round(ru.ru_maxrss / 1024, 1), "signal": os.WTERMSIG(wst) if os.WIFSIGNALED(wst) else None,
                      "exit": os.WEXITSTATUS(wst) if os.WIFEXITED(wst) else None}
    if report is not None and "records" not in report:
        report = None
    if report is not None and tq and tid in report.get("records", {}):
        report["records"][tid]["target_queries"] = tq
    DONE_TIDS[tid] = task
    RUN_OBS.extend([tid, enc(x), enc(y)] for x, y in trace)
    RUN_OBS.extend([q, a, b] for q, a, b in tq)
    if report is not None and os.environ.get("AR30_PROF") and report.get("profile") is not None:
        os.makedirs(os.environ["AR30_PROF"], exist_ok=True)
        json.dump({"profile": report["profile"], "boot_cpu": report.get("boot_cpu"), "cpu": cpu},
                  open(os.path.join(os.environ["AR30_PROF"], f"{tid}.json"), "w"))
    if report is not None:
        LAST_BOOT[0] = report.get("boot_cpu")
    if report is None:
        LAST_ERR[0] = err
    return fit, tid, report, trace, cpu


def _sstore_key(dom):
    """AR29: the structure's definition = the domain's universe and its operations' behaviour (tables on a fixed probe of
    the universe; some operations are builtins without source)"""
    import loop2, loop3
    loop3.set_dom(dom)
    U = list(loop2.DOM.get("universe") or [])
    rng = random.Random("AR29-key"); P = rng.sample(U, min(60, len(U))) if U else []
    tab = [(k, [repr(f(a)) for a in P]) for k, f in sorted(loop2.UNARY.items())]
    tab += [(k, [repr(f(a, b)) for a in P[:20] for b in P[:20]]) for k, f in sorted(loop2.BINARY.items())]
    return hashlib.sha256((dom + repr(U) + repr(tab)).encode()).hexdigest()[:16]


STORE_DIR = os.environ.get("AR29_STORE", "results/L3/ar29/structure_store")


def _sstore_load(dom, arm):
    p = os.path.join(STORE_DIR, f"{arm}_{dom}_{_sstore_key(dom)}.json")
    return json.load(open(p)) if os.path.exists(p) else None


def _sstore_save(e, arm):
    d = (e.get("spec") or {}).get("dom")
    if d is None or (e["spec"].get("aut") is None and _sstore_load(d, arm) is not None):
        return                                       # never replace a stored structure by one with less computed
    os.makedirs(STORE_DIR, exist_ok=True)
    json.dump(e, open(os.path.join(STORE_DIR, f"{arm}_{d}_{_sstore_key(d)}.json"), "w"))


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
    seen = {x for x, _ in fit} | {x for x, y in trace if y is not None}   # AR54: only a revealed label leaves the judged set
    n = 0
    scoped = spec.get("form") == "STRUCT" and spec.get("scope") is not None    # AR22: abstention outside the declared scope
    if scoped:
        import l3struct
    abstained = 0
    for x in task._hidden(seen):
        if scoped and not l3struct.in_scope(spec, x):
            abstained += 1
            continue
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
    return ("PARTIAL" if abstained else "VERIFIED"), n


def main(which, arm, outdir):
    os.makedirs(outdir, exist_ok=True)
    FAMS = ("D1", "D2", "E1", "E2", "R1", "R2", "S1", "TC", "S2", "S3", "S3N", "S4", "S5", "S6", "S6B", "S7", "S8", "S8B", "S9", "S10", "S10B", "S11", "S12", "S12B", "S13", "S13D", "S14", "S14D", "S14N", "S15", "S15D", "S16", "S16D", "S17", "S17D", "S18", "S18D", "S19", "S19D", "OEIS53", "OEIS54", "F55R")
    CUMUL = which in ("S19", "S19D", "S18", "S18D", "S17", "S17D", "S16", "S16D", "S13", "S13D", "S3", "S3N", "S4", "S5", "S6", "S6B", "S7", "S8", "S8B", "S9", "S10", "S10B", "S11", "S12", "S12B")                           # AR11 R: every earlier generation's laws are passed on
    strat = {}
    if which in ("X21", "X22"):                      # AR21/AR22 independent sets (query cap 16 in every generation)
        import l3ar21_tasks
        tasks = l3ar21_tasks.tasks(T, seed="AR21-X" if which == "X21" else "AR22-X")
    elif which == "L26":                             # AR26 independent rel lineages (generation 1 in FACT's class)
        import l3ar26_tasks
        tasks = l3ar26_tasks.tasks(T)
    elif which == "R24":                             # AR24 independent rel set (types A/B/C), query cap 16
        import l3ar24_tasks
        tasks = l3ar24_tasks.tasks(T)
    else:
        tasks = family_tasks(which) if which in FAMS else public_tasks(which)
    bank, rows = {}, []
    sstore = {}
    if arm in PERSIST_DISK:                         # AR29: load structure knowledge stored by earlier runs (same definition)
        for d in ("rel", "list", "nat"):
            e = _sstore_load(d, arm)
            if e is not None:
                sstore[d] = e
    if (AR3_OPTS.get(arm) or {}).get("inherit") and which in ("S17", "S17D"):     # AR51: start from acquired knowledge
        bank = inherited()
    CONSOL_LOG.clear()
    for g in sorted({t.generation for t in tasks}):
        if (AR3_OPTS.get(arm) or {}).get("consolidate"):           # AR51: improve the library before each generation
            bank = {d: consolidate(arm, d, v, g) for d, v in bank.items()}
        nxt = {d: list(v) for d, v in bank.items()} if CUMUL else {}
        sdelta = {}
        for t in [t for t in tasks if t.generation == g]:
            cap = 0 if (which in FAMS and g == 1) else 16
            cap = t.meta.get("cap", cap) if isinstance(t.meta, dict) else cap      # AR45: a situation's own query cap
            lib = bank.get(t.domain, []) if ARMS[arm][2] else []
            if arm in PERSIST_STRUCT and t.domain in sstore:             # AR22: the run's structure knowledge store
                lib = [e for e in lib if (e.get("spec") or {}).get("form") != "STRUCTURE"] + [sstore[t.domain]]
            if arm in MACRO:                              # AR10 macro control: the true laws given by a human
                lib = list(t.meta.get("macro", []))
            if os.environ.get("AR45_DUMP") and t.name in os.environ["AR45_DUMP"].split(","):   # diagnosis only
                json.dump(lib, open(os.path.join(outdir, f"libdump_{t.name}.json"), "w"), default=str)
            fit, tid, report, trace, cpu = run_session(t, arm, lib, cap, strat.get(t.domain))
            rec = (report or {}).get("records", {}).get(tid, {})
            t0 = time.process_time()
            verdict, checked = ("DEFECT", 0) if report is None else score(t, rec.get("spec"), rec.get("status"), fit, trace)
            vcpu = round(time.process_time() - t0, 3)
            returned = (report or {}).get("library", []) if t.form == "regular" else []
            for e in returned:
                if (e.get("spec") or {}).get("form") == "STRUCTURE":
                    sstore[(e["spec"] or {}).get("dom", t.domain)] = e
                    if arm in PERSIST_DISK:
                        _sstore_save(e, arm)
            nxt.setdefault(t.domain, []).extend(returned)
            for k, v in ((report or {}).get("strategy_delta") or {}).items():
                sdelta.setdefault(t.domain, {})[k] = sdelta.setdefault(t.domain, {}).get(k, 0) + v
            row = {"set": which, "arm": arm, "name": t.name, "strategy_in": (report or {}).get("strategy_in"), "domain": t.domain, "generation": g, "verdict": verdict,
                   "checked": checked, "status": rec.get("status"), "spec": rec.get("spec"), "hypothesis": rec.get("hypothesis"),
                   "queries": len(trace), "worker_task_cpu": rec.get("cpu"), "process_cpu": cpu, "score_cpu": vcpu,
                   "revision": rec.get("revision"), "revision_candidates": rec.get("revision_candidates"),
                   "critique": [{k: c.get(k) for k in ("refuted", "queries", "cpu", "state")} for c in rec.get("critique") or []],
                   "library_in": len(lib), "library_out": len(returned), "ingest": ((report or {}).get("invention") or {}).get("ingest"),
                   "meta": t.meta, "cpu_budget_hit": rec.get("cpu_budget_hit", False),
                   "verify": rec.get("verify"), "pipeline_calls": rec.get("pipeline_calls"),
                   "calls": ((report or {}).get("invention") or {}).get("calls"),
                   "stderr_tail": LAST_ERR[0] if report is None else None,
                   "trace": [[enc(x), enc(y)] for x, y in trace], "rusage": dict(LAST_RUSAGE[0]),
                   "queries_by_phase": rec.get("queries_by_phase"), "levels": rec.get("levels"), "evidence": rec.get("evidence"),
                   "arm_opts": AR3_OPTS.get(arm), "levellog": rec.get("levellog"), "streams": rec.get("streams"),
                   "cegis": rec.get("cegis"), "struct": rec.get("struct"),
                   "struct_calls": rec.get("struct_calls"), "search_skipped": rec.get("search_skipped", False),
                   "applicability": rec.get("applicability"), "fact": rec.get("fact"), "search_cpu": rec.get("search_cpu"),
                   "common_check": rec.get("common_check"), "gate": rec.get("gate"), "inexpressible": rec.get("inexpressible"), "struct_profile": rec.get("struct_profile"),
                   "struct_feasibility": rec.get("struct_feasibility"), "active_witness": rec.get("active_witness"),
                   "reassess": rec.get("reassess"), "maintenance": rec.get("maintenance"), "claim_gate": rec.get("claim_gate"), "invention": rec.get("invention"), "discrimination": rec.get("discrimination"), "decided": rec.get("decided"),
                   "target_queries": rec.get("target_queries"), "target_resolutions": rec.get("target_resolutions"),
                   "lib_view": rec.get("lib_view")}   # AR15 B: C2 stats; AR21: structural construction
            rows.append(row)
            print(which, arm, t.name, verdict, rec.get("status"), (rec.get("spec") or {}).get("form"), len(trace), cpu,
                  (rec.get("revision") or ""), flush=True)
        bank = nxt
        for d, dl in sdelta.items():
            for k, v in dl.items():
                strat.setdefault(d, {})[k] = strat.setdefault(d, {}).get(k, 0) + v
    if CONSOL_LOG:
        json.dump(CONSOL_LOG, open(os.path.join(outdir, f"{which}_{arm}_consolidation.json"), "w"), indent=1, default=str)
    json.dump(rows, open(os.path.join(outdir, f"{which}_{arm}.json"), "w"), indent=1, default=str)


AR3_OPTS["I47"] = dict(AR3_OPTS["C29R"], invent="rel", invent_reserve=8)   # AR47: relational invention (self-relation)
AR3_OPTS["STD47"] = dict(AR3_OPTS["C29R"], invent="std", invent_reserve=8)  # AR47: standard enumeration, same grammar
AR3_OPTS["I47MOFF"] = dict(AR3_OPTS["I47"])                     # AR47: invention allowed, no accumulated knowledge
for _a in ("I47", "STD47", "I47MOFF"):
    ARMS[_a] = ARMS["C29R"]
    PERSIST_DISK.add(_a); PERSIST_STRUCT.add(_a)
ARMS["I47MOFF"] = (ARMS["C29R"][0], ARMS["C29R"][1], False)
AR3_OPTS["I47NOLIB"] = dict(AR3_OPTS["I47"])                    # AR47: invention allowed, lineage library removed every
ARMS["I47NOLIB"] = (ARMS["C29R"][0], ARMS["C29R"][1], False)    # generation; the warm structure store is kept
PERSIST_DISK.add("I47NOLIB"); PERSIST_STRUCT.add("I47NOLIB")
_B = dict(invent_small=5, invent_pairs=5, invent_verify=1)       # AR47b: no query reserve; invention uses what is left
AR3_OPTS["I47b"] = dict(AR3_OPTS["C29R"], invent="rel", **_B)
AR3_OPTS["STD47b"] = dict(AR3_OPTS["C29R"], invent="std", **_B)
AR3_OPTS["I47bNOLIB"] = dict(AR3_OPTS["I47b"])
for _a in ("I47b", "STD47b", "I47bNOLIB"):
    ARMS[_a] = ARMS["C29R"]; PERSIST_DISK.add(_a); PERSIST_STRUCT.add(_a)
ARMS["I47bNOLIB"] = (ARMS["C29R"][0], ARMS["C29R"][1], False)
# AR48 (contract results/L3/L3_AR48_CONTRACT.md): transfer of the engine's own REC laws from another domain
AR3_OPTS["T48"] = dict(AR3_OPTS["I47b"], invent_list="transfer")      # source: S13 laws returned by I47b (AR47b)
AR3_OPTS["X48"] = dict(AR3_OPTS["I47b"], invent_list="transfer")      # irrelevant knowledge: 11 non-REC laws of the same run
AR3_OPTS["NOSRC48"] = dict(AR3_OPTS["I47b"], invent_list="transfer")  # no source law (removal)
AR3_OPTS["GEN48"] = dict(AR3_OPTS["I47b"], invent_list="generic")     # the form declared for every domain, no source
for _a in ("T48", "X48", "NOSRC48", "GEN48"):
    ARMS[_a] = ARMS["C29R"]; PERSIST_DISK.add(_a); PERSIST_STRUCT.add(_a)
AR3_OPTS["Q49"] = dict(AR3_OPTS["C29R"], substrate=True)            # AR49: general substrate, no solution form
ARMS["Q49"] = ARMS["C29R"]; PERSIST_DISK.add("Q49"); PERSIST_STRUCT.add("Q49")
AR3_OPTS["Q49NOLIB"] = dict(AR3_OPTS["Q49"])                             # AR50: knowledge removed for every task
AR3_OPTS["G50"] = dict(AR3_OPTS["Q49"], experience=True)                # AR50: earlier discoveries order the next search
for _a in ("Q49NOLIB", "G50"):
    ARMS[_a] = ARMS["C29R"]; PERSIST_DISK.add(_a); PERSIST_STRUCT.add(_a)
ARMS["Q49NOLIB"] = (ARMS["C29R"][0], ARMS["C29R"][1], False)
# AR51 (contract results/L3/L3_AR51_CONTRACT.md): improving acquired knowledge between generations (consolidation)
for _a, _b, _o in (("Q49I", "Q49", {}), ("G50I", "G50", {}), ("I51", "Q49", {"consolidate": True, "consolidate_cpu": 10.0}), ("G51", "G50", {"consolidate": True, "consolidate_cpu": 10.0})):
    AR3_OPTS[_a] = dict(AR3_OPTS[_b], inherit=True, **_o)
    ARMS[_a] = ARMS["C29R"]; PERSIST_DISK.add(_a); PERSIST_STRUCT.add(_a)
AR3_OPTS["G52"] = dict(AR3_OPTS["G51"], inherit=False, discriminate=True)   # AR52: + evidence scope by competing structures
AR3_OPTS["I51S"] = dict(AR3_OPTS["I51"], inherit=False)                       # AR52: AR51 arms without inheritance
AR3_OPTS["G51S"] = dict(AR3_OPTS["G51"], inherit=False)
for _a in ("G52", "I51S", "G51S"):
    ARMS[_a] = ARMS["C29R"]; PERSIST_DISK.add(_a); PERSIST_STRUCT.add(_a)
INHERIT_SRC = "results/L3/ar50/runs/S16_Q49.json"          # the knowledge Q49 acquired on S16 (its own answers)
CONSOL_LOG = []


def inherited():
    bank = {}
    for r in json.load(open(os.path.join(HERE, INHERIT_SRC))):
        if r.get("spec"):
            bank.setdefault(r["domain"], []).append({"id": "S16:" + r["name"], "spec": r["spec"]})
    return bank


def consolidate(arm, dom, library, gen):
    """one consolidation session of the arm's own engine over its library (no task, no query); CPU is counted"""
    _, deploy, _ = ARMS[arm]
    pub = {"domain": dom, "library": library, "ar3": AR3_OPTS[arm]}
    def limits():
        resource.setrlimit(resource.RLIMIT_CPU, (300, 301))
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT, MEM_LIMIT))
    child = subprocess.Popen([sys.executable, "-B", "l3w_worker.py", ARMS[arm][0]], cwd=deploy, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, env=dict(os.environ, AR1_DEPLOY=EVAL1), preexec_fn=limits)
    out, err = child.communicate(json.dumps({"kind": "consolidate", "public": pub}) + "\n")
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    res = None
    for line in out.splitlines():
        if line.startswith("["):
            m = json.loads(line)
            if m[0] == "result":
                res = m[1]
    if res is None:
        CONSOL_LOG.append({"gen": gen, "dom": dom, "error": err[-800:]})
        return library
    CONSOL_LOG.append({"gen": gen, "dom": dom, "cpu": res["cpu"], "log": res["log"]})
    return res["library"]


# AR53 (contract results/L3/L3_AR53_CONTRACT.md): one substrate - discovery, justification, computation removal
AR3_OPTS["N53SCAN"] = dict(AR3_OPTS["G52"])                                        # vocabulary (C1/LC), no index
AR3_OPTS["N53"] = dict(AR3_OPTS["G52"], lib_dedup=True, lib_stage=True, c1_stage=True)   # + fingerprint index (AR45 assets)
AR3_OPTS["N53NOVOCAB"] = dict(AR3_OPTS["N53"])                                     # knowledge removed for every task
for _a in ("N53SCAN", "N53", "N53NOVOCAB"):
    ARMS[_a] = ARMS["C29R"]; PERSIST_DISK.add(_a); PERSIST_STRUCT.add(_a)
ARMS["N53NOVOCAB"] = (ARMS["C29R"][0], ARMS["C29R"][1], False)
for _a in ("M54", "M54S"):                                              # AR54 (l3m54.py; library kept like C29R)
    ARMS[_a] = ARMS["C29R"]
FOREIGN_SRC = {"T48": "results/L3/ar47/runs_b/S13_I47b.json", "X48": "results/L3/ar47/runs_b/S13_I47b.json"}


def foreign_for(arm):
    """the REC laws the engine itself returned in the source run (engine answer only; the judge's verdict is not used)"""
    if arm not in FOREIGN_SRC:
        return []
    d = json.load(open(os.path.join(HERE, FOREIGN_SRC[arm])))
    rows = d["rows"] if isinstance(d, dict) else d
    rec = [{"id": r["name"], "dom": r["domain"], "spec": r["spec"]} for r in rows if (r.get("spec") or {}).get("form") == "REC"]
    if arm == "X48":                                 # the same number of laws from the same run, none of them REC
        return [{"id": r["name"], "dom": r["domain"], "spec": r["spec"]} for r in rows
                if r.get("spec") and r["spec"].get("form") != "REC"][:len(rec)]
    return rec
for _a, _b in (("A46nMOFF", "A46n"), ("C29RMOFF", "C29R")):    # AR47 diagnosis: same engine, empty library every task
    ARMS[_a] = (ARMS[_b][0], ARMS[_b][1], False)
for _a in ("A46nMOFF", "C29RMOFF", "I47MOFF"):                  # no structure / disk store either: nothing carried over
    PERSIST_STRUCT.discard(_a); PERSIST_DISK.discard(_a)


if __name__ == "__main__":
    main(*sys.argv[1:4])

