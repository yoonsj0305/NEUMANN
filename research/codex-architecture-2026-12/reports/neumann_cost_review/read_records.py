"""Recompute cost contrasts from preserved records without running solvers."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
from statistics import median
import sys


def ns(seconds):
    return int(Decimal(str(seconds)) * 1_000_000_000)


def stats(values):
    return dict(n=len(values), median=median(values), low=min(values), high=max(values),
                histogram=dict(sorted(Counter(values).items())))


def main(outputs):
    tracked = {}

    def read(relative):
        content = (outputs / relative).read_bytes()
        tracked[relative] = sha256(content).hexdigest()
        return json.loads(content)

    def read_text(relative):
        content = (outputs / relative).read_bytes()
        tracked[relative] = sha256(content).hexdigest()
        return content.decode('utf-8')

    latest = 'neumann_discovery_cost/main/'
    times = read(latest+'measurements.json')
    measures, paired = {}, {}
    tick_gcd_ns = 0
    for context, arms in times.items():
        typed = {}
        for arm, runs in arms.items():
            rows = [read(f'{latest}{context}-{arm}-{i}.json') for i in range(len(runs))]
            assert len(rows) == 9 and all(row['verified'] for row in rows)
            assert all(row['case'] == context and row['mode'] == arm for row in rows)
            assert len({(row['observed'], row['network']['butterfly']) for row in rows}) == 1
            phases = {name:[r[name] for r in rows] for name in ('source_ns','discovery_ns','proof_ns')}
            phases['whole_ns'] = [ns(run['cpu']) for run in runs]
            for values in phases.values():
                for value in values:
                    tick_gcd_ns = gcd(tick_gcd_ns, value)
            phases['unattributed_ns'] = [total-source-generate-proof for total,source,generate,proof
                                           in zip(phases['whole_ns'], phases['source_ns'],
                                                  phases['discovery_ns'], phases['proof_ns'])]
            phases['without_measured_discovery_ns'] = [a-b for a,b in zip(phases['whole_ns'], phases['discovery_ns'])]
            typed[arm] = dict(timing={name:stats(values) for name, values in phases.items()},
                              observations=rows[0]['observed'], butterfly=rows[0]['network']['butterfly'],
                              program_sha256=sha256(json.dumps(rows[0]['network'], sort_keys=True)
                                                     .encode('utf-8')).hexdigest(),
                              raw=phases['whole_ns'])
        measures[context] = typed
        paired[context] = {mode:stats([other-retained for other,retained in zip(
            typed[mode]['raw'], typed['retained']['raw'])])
            for mode in typed if mode != 'retained'}
    assert len({measures['related'][arm]['program_sha256']
                for arm in ('retained','rebuild','classical')}) == 1
    assert tick_gcd_ns == 15_625_000

    stem = 'neumann_open_intervention/'
    open_runs = read(stem+'measurements.json')['repeats']
    open_phases = {}
    for arm in ('retained','forgetting'):
        prior = [read(f'{stem}{arm}-{i}.json') for i in range(len(open_runs[arm]))]
        open_phases[arm] = dict(
            whole=stats([ns(r['process_cpu']) for r in open_runs[arm]]),
            phase={p:stats([ns(r['phases'][p]) for r in prior]) for p in prior[0]['phases']},
            work={k:stats([r['work'][k] for r in prior]) for k in prior[0]['work']})

    stem = 'neumann_partial_transfer/'
    partial = read(stem+'main/measurements.json')['runs']
    mapping = read(stem+'replay/measurements.json')['runs']['given_map']
    partial_tables = {}
    for arm in ('partial','direct','given_map'):
        runs = mapping if arm=='given_map' else partial[arm]
        path = 'replay' if arm=='given_map' else 'main'
        prep, edges, audits, truth = [],[],[],[]
        for i in range(len(runs)):
            row = read(f'{stem}{path}/{arm}-{i}.json')
            prep.append(row.get('preparation_ns', 0))
            cases = [case for batch in row['rounds'] for case in batch]
            edges.append(sum(case['stats'].get('alignment_edges',0) for case in cases))
            audits.append(sum(case['stats'].get('final_audit_cells',0) for case in cases))
            truth.append(tuple((case['id'], tuple((g['correct'], g['minimum'])
                         for g in case['goals'])) for case in cases))
        assert len(set(truth)) == 1
        partial_tables[arm] = dict(whole=stats([ns(x['cpu']) for x in runs]),
                                   preparation=stats(prep), alignment_edges=stats(edges),
                                   final_audit_cells=stats(audits))

    stem = 'neumann_utility/main/'
    utility_runs = read(stem+'measurements.json')['samples']
    utility = {}
    for arm in ('selective','always','direct'):
        rows = [read(f'{stem}{arm}-{r}.json') for r in range(len(utility_runs[arm]))]
        utility[arm] = dict(
            whole=stats([ns(x['cpu']) for x in utility_runs[arm]]),
            preparation=stats([r['preparation_ns'] for r in rows]),
            acquisition=stats([r['acquisition_ns'] for r in rows]),
            evaluation=stats([sum(case['decision_cpu_ns'] for batch in r['rounds'] for case in batch)
                              for r in rows]))

    stem = 'neumann_joint_discovery/runs/'
    joint_runs = read(stem+'measurements.json')['trials']
    joint = {}
    for arm in ('joint','separate','direct'):
        rows = [read(f'{stem}{arm}-{i}.json') for i in range(len(joint_runs[arm]))]
        work = []
        for row in rows:
            total = Counter()
            for batch in row['rounds']:
                for case in batch:
                    assert case['correct']
                    total.update(case['stats'])
            work.append(dict(total))
        assert all(item == work[0] for item in work)
        joint[arm] = dict(whole=stats([ns(x['cpu']) for x in joint_runs[arm]]), work=work[0])
    profile = read_text('neumann_joint_discovery/PROFILE.txt')
    joint['profile'] = dict(classify_cumulative_seconds=float(next(
        line.split()[3] for line in profile.splitlines() if 'study.py:69(classify)' in line)))

    print(json.dumps(dict(tick_gcd_ns=tick_gcd_ns, recent=measures, paired_delta=paired,
                          open_intervention=open_phases, partial_transfer=partial_tables,
                          knowledge_utility=utility, joint_discovery=joint, input_hashes=tracked), indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
