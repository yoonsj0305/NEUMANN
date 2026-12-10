"""Read frozen run records, recompute paired contrasts, and remake neural obligations."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def audit(outputs, destination):
    evidence = {}
    inputs = set()

    def load(folder, file):
        path = outputs / folder / file
        inputs.add(path)
        return read(path)

    proof = load('neumann_proof_scope', 'SUMMARY.json')['main']['arms']
    evidence['proof_scope'] = {arm:proof[arm]['median_cpu']
                               for arm in ('retained', 'cold', 'rebuilt', 'standard')}
    assert proof['retained']['median_cpu'] < proof['cold']['median_cpu']
    assert proof['standard']['median_cpu'] < proof['retained']['median_cpu']

    learned = load('neumann_learned_calculus', 'SUMMARY.json')
    columns = ('fresh_proposals', 'proof_valuations', 'median_cpu')
    evidence['learned_calculus'] = {
        arm:{metric:learned['main_counts'][arm][metric] for metric in columns}
        for arm in ('retained', 'cold', 'raw')}
    assert learned['same_rules_proofs_and_observations_after_erasure']
    for col in columns[:2]:
        assert len({counts[col] for counts in evidence['learned_calculus'].values()}) == 1

    joint = load('neumann_joint_discovery', 'SUMMARY.json')
    evidence['joint_discovery'] = {
        arm:dict(cpu=joint[arm]['cpu'], new_structures=joint[arm]['totals'].get('new_structures'))
        for arm in ('joint', 'forget', 'separate', 'direct')}
    assert joint['joint']['totals']['new_structures'] < joint['forget']['totals']['new_structures']
    assert joint['direct']['cpu'] < joint['joint']['cpu'] < joint['separate']['cpu']

    genesis1 = load('neumann_genesis', 'AUDIT.json')['assays']
    evidence['genesis1'] = {arm:genesis1[arm]['totals']['oracle_calls']
                            for arm in ('retain', 'forget', 'covering')}
    assert evidence['genesis1']['covering'] < evidence['genesis1']['retain'] < evidence['genesis1']['forget']

    genesis2 = load('neumann_genesis_runtime', 'AUDIT.json')['results']
    evidence['genesis2'] = {
        arm:{field:genesis2[arm][field] for field in ('verified', 'queries', 'source_replay')}
        for arm in ('retain','forget','bounds')}
    assert len({r['verified'] for r in evidence['genesis2'].values()}) == 1
    assert genesis2['retain']['queries'] == genesis2['forget']['queries']

    transfer = load('neumann_genesis_transfer', 'AUDIT.json')
    evidence['fsm_transfer'] = {
        arm:dict(external=d['totals']['external']['solved'],
                 same_law=d['totals']['recovery']['solved'])
        for arm,d in transfer['results'].items()}
    assert transfer['decision'] == 'STOP_EXPANSION' and not any(
        transfer[test] for test in ('cost_gate','capability_gate'))

    l3 = {}
    l3_dir = outputs/'neumann_l3'
    freeze = load('neumann_l3', 'FREEZE.json')
    for name, digest in freeze.items():
        path = l3_dir/name
        inputs.add(path)
        assert sha256(path.read_bytes()).hexdigest() == digest
    l3_audit = load('neumann_l3','AUDIT.json')['records']
    for mode, entry in l3_audit.items():
        stage = load('neumann_l3', f'main/{mode}.json')
        l3[mode] = dict(verified=entry.get('VERIFIED_ON_DOMAIN', 0), cases=len(stage['results']),
                        queries=sum(len(r['extra_observations']) for r in stage['results']),
                        programs=[r['program'] for r in stage['results']])
        assert l3[mode]['queries'] == entry['queries']
    for a,b in (('dev-reflect','dev-oracle'), ('library-reflect','library-oracle'),
                ('library-reflect','library-forget')):
        assert l3[a] == l3[b]
    evidence['l3'] = l3

    neural_folder = 'neumann_architecture_R5B'
    report = load(neural_folder, 'dreamcoder-supervised.json')
    old_proofs = load(neural_folder, 'dreamcoder-verified.json')
    declared = {r['id']: r for r in load(neural_folder, 'manifest.json')}
    dev = {r['id']: r for r in load(neural_folder, 'development-results.json')}
    dev_proofs = {r['id']: r for r in load(neural_folder, 'development-verified.json')}
    general_eval = {r['id']:r for r in load(neural_folder, 'evaluation-verified.json')}
    general_runs = {r['id']:r for r in load(neural_folder, 'evaluation-results.json')}
    overview = Counter()
    queries = []
    sys.path.insert(0, str(outputs/neural_folder))
    from run_grid import aliases
    from sygus import obligation, parse
    for module in ('run_grid.py', 'sygus.py', 'z3_verify.cjs'):
        inputs.add(outputs/neural_folder/module)
    per_arm = {}
    for mode in ('uniform','neural'):
        trials = [r for r in report['heldout'] if r['mode'] == mode]
        targets = {r['id'] for r in trials}
        assert len(trials) == len(targets) == 34
        overview.update(targets)
        saved = {r['id']:r for r in old_proofs if r['mode'] == mode}
        for row in trials:
            i = row['id']
            assert declared[i]['split'] == 'evaluation'
            if row['program'] is None or row['cpu_seconds'] > 1:
                continue
            path = outputs/neural_folder/'inputs'/f'{i}.sl'
            inputs.add(path)
            spec = aliases(parse(path.read_text(encoding='utf-8')))
            countermodel_query, grammar = obligation(spec, parse(row['program']))
            assert saved[i]['grammar'] == grammar
            queries.append(dict(id=i, mode=mode, grammar=grammar, obligation=countermodel_query))
        verified = sorted(i for i,r in saved.items() if r['status']=='unsat' and r['grammar'] is not False)
        per_arm[mode] = dict(trials=len(trials), verified=verified,
                             candidates=sum(r['candidates'] for r in trials),
                             search_cpu=sum(r['cpu_seconds'] for r in trials),
                             audit_cpu=sum(r['cpuSeconds'] for r in saved.values()))
    assert len(overview) == 34 and set(overview.values()) == {2}
    cold, warm = per_arm['uniform'], per_arm['neural']
    common = sorted(set(cold['verified']) & set(warm['verified']))
    new = sorted(set(warm['verified']) - set(cold['verified']))
    lost = sorted(set(cold['verified']) - set(warm['verified']))
    assert (len(common), len(new), len(lost)) == (3,1,0)
    teachers = report['training_frontiers']
    assert all(declared[i]['split']=='development' and dev_proofs[i]['status']=='unsat' for i in teachers)
    # Preserve the recorded synthesis-time field and verification-time field separately.
    teacher_costs = {i:dict(synthesis=dev[i]['cpu_seconds'], audit=dev_proofs[i]['cpuSeconds']) for i in teachers}
    ordinary_verified = sorted(i for i in overview if i in general_eval and
                               general_eval[i]['status']=='unsat' and
                               general_eval[i]['grammar'] is not False and
                               general_runs[i]['cpu_seconds']+general_eval[i]['cpuSeconds'] <= 60)
    for mode, identifiers, stored in (('cvc5', ordinary_verified, general_runs),
                                      ('teacher', teachers, dev)):
        for name in identifiers:
            source = outputs/neural_folder/'inputs'/f'{name}.sl'
            inputs.add(source)
            countermodel_query, grammar = obligation(aliases(parse(source.read_text(encoding='utf-8'))),
                                                         parse(stored[name]['candidate']))
            queries.append(dict(id=name, mode=mode, grammar=grammar, obligation=countermodel_query))
    evidence['learned_guidance'] = dict(
        results=per_arm, common=common, learned_only=new, uniform_only=lost,
        ordinary_verified_at_60s=ordinary_verified,
        learned_only_in_ordinary_cvc5=new[0] in ordinary_verified,
        training_cpu=report['preparation_and_fit_cpu_seconds'],
        teacher_costs=teacher_costs)
    destination.mkdir(exist_ok=False)
    (destination/'obligations.json').write_text(json.dumps(queries, indent=2), encoding='utf-8')
    (destination/'CONTRASTS.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    manifest = {path.relative_to(outputs).as_posix():sha256(path.read_bytes()).hexdigest()
                for path in sorted(inputs)}
    (destination/'INPUT_HASHES.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('outputs', type=Path)
    parser.add_argument('result', type=Path)
    options = parser.parse_args()
    audit(options.outputs.resolve(), options.result.resolve())
