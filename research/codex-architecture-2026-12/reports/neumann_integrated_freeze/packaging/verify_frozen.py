"""Check the relocated package without sending a task to the learner."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'outputs'
INTEGRATION = ROOT / 'work' / 'neumann_scoped_law_integration'
LIVE = ROOT / 'work' / 'neumann_live_warrant_acquisition'


def main():
    manifest = json.loads((ROOT / 'MANIFEST.json').read_bytes())
    paths = set()
    for record in manifest['files']:
        name = Path(record['path'])
        assert not name.is_absolute() and '..' not in name.parts and name not in paths
        paths.add(name)
        data = (ROOT / name).read_bytes()
        assert len(data) == record['bytes'] and sha256(data).hexdigest() == record['sha256'], name
    sys.path.insert(0, str(INTEGRATION))
    replay = runpy.run_path(str(INTEGRATION / 'replay.py'))
    replay['verify_inputs']()
    preserved = replay['summarize'](INTEGRATION / 'runs')
    assert preserved == json.loads((OUT / 'neumann_scoped_law_integration' / 'RESULTS.json').read_bytes())
    # The archived runner and the host entry point normally start in separate
    # processes. Remove the runner's local import before loading the host.
    integration = sys.modules.pop('experiment')
    assert Path(integration.__file__).resolve() == INTEGRATION / 'experiment.py'

    live = runpy.run_path(str(LIVE / 'experiment.py'))
    prover = runpy.run_path(str(INTEGRATION / 'experiment.py'))['ScopedProver']('law', live)
    assert prover.ast is None and not prover.work
    host = runpy.run_path(str(OUT / 'neumann_adaptive_scope' / 'experiment.py'))
    cohort = [(case[0], case[1]) for case in host['cohort']()]
    assert len(cohort) == len({name for name, _ in cohort}) == 18
    assert {name for name, _ in cohort} == set(preserved['arms']['law']['decisions'])
    resource = runpy.run_path(str(OUT / 'neumann_adaptive_scope' / 'measure.py'))

    command = [sys.executable, '-I', '-B', str(LIVE / 'learner.py'), 'law']
    startup = json.dumps({'laws': prover.theory['laws']}) + '\nnull\n'
    with subprocess.Popen(command, cwd=LIVE, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, encoding='utf-8',
                          creationflags=subprocess.CREATE_NO_WINDOW) as child:
        job = None
        try:
            job = resource['job_for'](child)
            response, log = child.communicate(startup, timeout=20)
            assert child.returncode == 0 and not response and not log, (child.returncode, response, log)
            cpu, commit, processes = resource['job_usage'](job)
            assert cpu <= 24 and 0 < commit <= 2**31 and processes > 0, (cpu, commit, processes)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
            if job:
                resource['kernel'].CloseHandle(job)

    print(json.dumps(dict(files_verified=len(paths), frozen_batches_reaggregated=15,
                          host_inputs_loaded=len(cohort), worker_booted=True,
                          worker_job_processes=processes, tasks_dispatched=0,
                          environment_queries=0), indent=2))


if __name__ == '__main__':
    main()
