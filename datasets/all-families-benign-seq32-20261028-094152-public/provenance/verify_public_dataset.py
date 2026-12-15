"""Check that the public dataset feeds the unchanged training loader exactly like the original.

Uses the published loader (training/preprocess_v201/dataset.py) without modification:
1. verify_checksums / require_binary_labels / read_splits pass on the public package;
2. iter_examples yields the same (features, context) stream from public and original, both views;
3. every run field kept in the public runs file equals the original value;
4. per-split sequence/run counts match the thesis split summary, and encoded inputs are hashed.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'opensource' / 'sysmon-ransomware-research' / 'training' / 'preprocess_v201'))
import dataset  # noqa: E402  (published loader, unchanged)

NAME = 'all-families-benign-seq32-20261028-094152'
ORIGINAL = ROOT / 'data' / 'SysmonPrepared' / NAME
PUBLIC_ROOT = ROOT / 'data' / 'SysmonPublic' / (NAME + '-public')
PUBLIC = PUBLIC_ROOT / 'dataset'
SPLITS = PUBLIC_ROOT / 'reference' / 'splits.csv'
SUMMARY = ROOT / 'results' / 'cnn_lstm_20261028T015318Z_aa5a0561' / 'split_summary.json'


def stream_digest(directory, view):
    h, n = hashlib.sha256(), 0
    for example in dataset.iter_examples(directory, view):
        h.update(json.dumps(example, sort_keys=True, ensure_ascii=False).encode('utf-8'))
        n += 1
    return n, h.hexdigest()


def main():
    report = {}
    dataset.verify_checksums(ORIGINAL)
    dataset.verify_checksums(PUBLIC)
    dataset.require_binary_labels(PUBLIC)
    assignment = dataset.read_splits(PUBLIC, SPLITS)
    report['candidate_runs_in_split'] = len(assignment)

    kept = json.loads((PUBLIC_ROOT / 'PUBLIC_DERIVATION.json').read_text(encoding='utf-8'))['files']['runs.jsonl.gz']['fields']
    original_runs = {r['run_key']: r for r in dataset.read_rows(ORIGINAL, 'runs')}
    public_runs = {r['run_key']: r for r in dataset.read_rows(PUBLIC, 'runs')}
    if original_runs.keys() != public_runs.keys():
        raise SystemExit('run set differs')
    for key, run in public_runs.items():
        if any(run[f] != original_runs[key][f] for f in kept):
            raise SystemExit('run field differs: ' + key)
    report['runs'] = len(public_runs)

    for view in ('system', 'related'):
        a, b = stream_digest(ORIGINAL, view), stream_digest(PUBLIC, view)
        if a != b:
            raise SystemExit(f'{view} example stream differs: {a} vs {b}')
        report[f'{view}_sequences'] = a[0]
        report[f'{view}_stream_sha256'] = a[1]

    expected = json.loads(SUMMARY.read_text(encoding='utf-8'))
    for split in ('train', 'validation', 'test'):
        h, n, runs = hashlib.sha256(), 0, set()
        for e in dataset.iter_numeric_examples(PUBLIC, 'system', SPLITS, split):
            h.update(json.dumps([e['x'], e['mask'], e['y'], e['weight']]).encode('ascii'))
            n += 1
            runs.add(e['context']['run_key'])
        if n != expected[split]['sequences'] or len(runs) != expected[split]['runs']:
            raise SystemExit(f'{split}: {n} sequences / {len(runs)} runs, expected {expected[split]}')
        report[split] = {'sequences': n, 'runs': len(runs), 'encoded_input_sha256': h.hexdigest()}

    report['result'] = 'PASS'
    out = PUBLIC_ROOT / 'VERIFICATION.json'
    out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
