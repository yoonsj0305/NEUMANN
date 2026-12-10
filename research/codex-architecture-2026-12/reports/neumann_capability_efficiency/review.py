"""Read frozen outcomes and evaluate conditional Amdahl models."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def compare(left, right):
    return dict(left_verified=len(left), right_verified=len(right), shared=len(left & right),
                left_only=sorted(left-right), right_only=sorted(right-left),
                same_certified_cases=left == right)


def main(root):
    hashes = {}

    def read(name):
        content = (root/name).read_bytes()
        hashes[name] = sha256(content).hexdigest()
        return json.loads(content)

    l3 = read('neumann_l3/AUDIT.json')['records']

    def certified_l3(key):
        return {r['family']+'/'+r['seed'] for r in l3[key]['certificates']
                if r['status'] == 'VERIFIED_ON_DOMAIN'}

    def certified_genesis(mode):
        data = read(f'neumann_genesis_runtime/main/{mode}-0.json')
        return {r['task'] for batch in data['rounds'] for r in batch if r['status']=='VERIFIED'}

    fsm = read('neumann_genesis_transfer/AUDIT.json')
    neural = read('neumann_direction_audit/CONTRASTS.json')['learned_guidance']
    capabilities = dict(
        l3_development_reflect_vs_existing=compare(certified_l3('dev-reflect'),certified_l3('dev-off')),
        l3_external_reflect_vs_existing=compare(certified_l3('library-reflect'),certified_l3('library-off')),
        l3_external_reflect_vs_oracle=compare(certified_l3('library-reflect'),certified_l3('library-oracle')),
        l3_external_reflect_vs_rebuild=compare(certified_l3('library-reflect'),certified_l3('library-forget')),
        genesis2_retained_vs_bounds=compare(certified_genesis('retain'),certified_genesis('bounds')),
        fsm_external_vs_suffix=dict(learned=fsm['results']['learned']['totals']['external']['solved'],
                                    suffix=fsm['results']['suffix']['totals']['external']['solved'],
                                    **fsm['comparisons']['suffix']['external']),
        dreamcoder_neural_vs_uniform=compare(set(neural['results']['neural']['verified']),
                                             set(neural['results']['uniform']['verified'])))
    assert capabilities['genesis2_retained_vs_bounds']['left_verified'] == 33
    assert capabilities['genesis2_retained_vs_bounds']['right_verified'] == 33
    assert capabilities['l3_external_reflect_vs_oracle']['same_certified_cases']
    assert capabilities['l3_external_reflect_vs_rebuild']['same_certified_cases']
    recent = 'neumann_discovery_cost'
    whole = read(recent+'/main/measurements.json')['related']['erased']
    triples = [(Fraction(str(run['cpu'])),
                Fraction(read(f'{recent}/main/related-erased-{i}.json')['discovery_ns'],10**9))
               for i, run in enumerate(whole)]
    representative_p = median(piece/total for total,piece in triples)
    assert representative_p == Fraction(1,7)
    effects = []
    for speed in (10,128,256,1000,None):
        speedups = [total/(total-piece+(piece/speed if speed else 0)) for total,piece in triples]
        effects.append(dict(local_speed=speed, median_speedup=float(median(speedups)),
                            min=float(min(speedups)), max=float(max(speedups))))
    thresholds = []
    for wanted in (10,100):
        for speed in (10,100,None):
            for extra in (Fraction(0), Fraction(1,100)):
                part = (1-Fraction(1,wanted)+extra)/(1-Fraction(1,speed) if speed else 1)
                thresholds.append(dict(target=wanted, local_speed=speed, additional_cost=float(extra),
                                       minimum_fraction=float(part), possible_in_model=part<=1))
    print(json.dumps(dict(capabilities=capabilities,
                          amdahl=dict(baseline='erased ablation; not the strongest method',
                                     assumptions='fixed tasks/output; unchanged rest; local speeds hypothetical',
                                     median_cost_share=float(representative_p),
                                     per_repeat_effects=effects, required_shares=thresholds),
                          source_hashes=hashes), indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
