"""Check the recorded local research assets without changing them."""
from hashlib import file_digest
import json
from pathlib import Path
import sys


def main():
    freeze = Path(__file__).resolve().parent
    workspace = freeze.parent.parent
    expected = json.loads((freeze / 'SNAPSHOT.json').read_text(encoding='utf-8'))
    failures = []
    for name, metadata in expected['files'].items():
        asset = workspace / name
        if not asset.is_file():
            failures.append((name, 'missing'))
            continue
        with asset.open('rb') as stream:
            actual = file_digest(stream, 'sha256').hexdigest()
        if actual != metadata['sha256'] or asset.stat().st_size != metadata['bytes']:
            failures.append((name, 'content changed'))
    print(json.dumps(dict(checked=len(expected['files']), failures=failures), indent=2))
    return bool(failures)


if __name__ == '__main__':
    sys.exit(main())
