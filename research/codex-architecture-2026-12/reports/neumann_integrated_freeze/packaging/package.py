"""Freeze the exact runnable source and its existing validation records."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'outputs'
AREA = OUT / 'neumann_integrated_freeze'
ZIP_NAME = 'NEUMANN_integration_freeze.zip'


def inputs():
    files = {}
    manifest_areas = ('neumann_scoped_law_integration', 'neumann_axiom_observation_link',
                      'neumann_live_warrant_acquisition')
    for area in manifest_areas:
        manifest = OUT / area / 'EVIDENCE.sha256'
        files[manifest.relative_to(ROOT).as_posix()] = manifest.read_bytes()
        for line in manifest.read_text().splitlines():
            digest, name = line.split('  ', 1)
            content = (ROOT / name).read_bytes()
            assert sha256(content).hexdigest() == digest, name
            files[name] = content

    frozen = 'outputs/neumann_adaptive_scope/FREEZE.json'
    files[frozen] = (ROOT / frozen).read_bytes()
    for name, digest in json.loads(files[frozen]).items():
        content = (ROOT / name).read_bytes()
        assert sha256(content).hexdigest() == digest, name
        files[name] = content
        if name.startswith('work/neumann_adaptive_scope/'):
            copy = 'outputs/neumann_adaptive_scope/' + Path(name).name
            assert (ROOT / copy).read_bytes() == content, copy
            files[copy] = content

    for area, components in (
        ('neumann_binding', ('binding.py',)),
        ('neumann_premise_warrant', ('discover.py', 'experiment.py')),
        ('neumann_common_knowledge', ('core.py',)),
    ):
        archive = OUT / area
        receipt = archive / 'SHA256.json'
        files[receipt.relative_to(ROOT).as_posix()] = receipt.read_bytes()
        checksums = json.loads(receipt.read_bytes())
        for component in components:
            data = (archive / component).read_bytes()
            assert sha256(data).hexdigest() == checksums[component]
            files[(archive / component).relative_to(ROOT).as_posix()] = data
    for name in ('README.md', 'EVALUATION.md'):
        files[name] = (AREA / name).read_bytes()
    files['verify_frozen.py'] = (HERE / 'verify_frozen.py').read_bytes()
    return files


def write_archive(destination, files):
    with ZipFile(destination, 'w') as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name, (2026, 12, 11, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            archive.writestr(entry, data)


def main(checkout):
    paths = inputs()
    manifest = dict(
        frozen_date='2026-12-11',
        north_star='Frontier-level problem solving with minimum necessary computation.',
        status='frozen_research_candidate',
        environment=dict(platform='Windows', python='3.14.8', gpu=False),
        scope=dict(historical_cases=18, historical_batches=15, independent_evaluation=False),
        files=[dict(path=name, sha256=sha256(data).hexdigest(), bytes=len(data))
               for name, data in sorted(paths.items())],
    )
    frozen = (json.dumps(manifest, indent=2) + '\n').encode()
    destination = AREA / ZIP_NAME
    write_archive(destination, dict(paths, **{'MANIFEST.json': frozen}))
    (AREA / 'MANIFEST.json').write_bytes(frozen)
    checkout.mkdir()
    with ZipFile(destination) as archive:
        assert archive.testzip() is None
        archive.extractall(checkout)
    audit = subprocess.run([sys.executable, '-I', '-B', str(checkout / 'verify_frozen.py')],
                           cwd=checkout, capture_output=True)
    if audit.returncode:
        sys.stderr.buffer.write(audit.stderr)
    audit.check_returncode()
    result = json.loads(audit.stdout)
    result.update(zip_sha256=sha256(destination.read_bytes()).hexdigest(),
                  archive_bytes=destination.stat().st_size, crc='PASS')
    (AREA / 'VERIFIED.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
