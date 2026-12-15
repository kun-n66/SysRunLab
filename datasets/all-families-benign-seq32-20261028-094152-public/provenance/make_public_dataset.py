"""Build a de-identified public copy of the thesis dataset that the unchanged loader can train on.

Source : data/SysmonPrepared/all-families-benign-seq32-20261028-094152 (immutable, untouched)
Output : data/SysmonPublic/all-families-benign-seq32-20261028-094152-public

Copied byte-for-byte: features, sequences, both schemas, summary.json.
Reduced (fields the training code reads, plus audit counts): runs, events.
Dropped: raw event_data, computer names, paths, command lines, run metadata, manifest/review CSVs.
"""
import gzip
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = 'all-families-benign-seq32-20261028-094152'
SRC = ROOT / 'data' / 'SysmonPrepared' / NAME
OUT = ROOT / 'data' / 'SysmonPublic' / (NAME + '-public')
SPLITS = ROOT / 'results' / 'cnn_lstm_20261028T015318Z_aa5a0561' / 'splits.csv'
ORIGINAL_MANIFEST_SHA256 = '82e04daedb6c7ca650ad26a9169d739e19090fdaa25801508a23605331e25d83'
SPLIT_SHA256 = '7516b569aae2c455ad5e7d464440c41809ee4cfcb0628f4bbe66f0b15fa6ca45'

VERBATIM = ['features.jsonl.gz', 'sequences.jsonl.gz', 'feature_schema.json',
            'numeric_schema.json', 'summary.json']
RUN_FIELDS = ['run_key', 'run_id', 'sample_sha256', 'group_id', 'family', 'label', 'label_scope',
              'behavior_review', 'start_mode', 'collection_status', 'transport_complete',
              'quality_pass', 'training_candidate', 'quality_issues', 'parsed_event_count',
              'window_event_count', 'model_event_count', 'model_related_event_count']
# Exactly what dataset.iter_examples() checks, plus event_id for readability.
EVENT_FIELDS = ['event_uid', 'run_key', 'sequence', 'event_id', 'selected_utc', 'phase',
                'relation', 'model_eligible']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def read_jsonl(path):
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for line in stream:
            yield json.loads(line)


def write_jsonl(path, rows):
    count = 0
    with open(path, 'wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0, compresslevel=9) as gz:
        for row in rows:
            gz.write((json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8'))
            count += 1
    return count


def main():
    manifest = SRC / 'SHA256SUMS.txt'
    if sha256(manifest) != ORIGINAL_MANIFEST_SHA256:
        raise SystemExit('source checksum manifest is not the thesis dataset')
    original = {}
    for line in manifest.read_text(encoding='ascii').splitlines():
        digest, name = line.split('  ', 1)
        if sha256(SRC / name) != digest:
            raise SystemExit('source file changed: ' + name)
        original[name] = digest
    if sha256(SPLITS) != SPLIT_SHA256:
        raise SystemExit('split file is not the thesis split')
    if OUT.exists():
        raise SystemExit(f'{OUT} already exists; remove it or choose a new name')
    data = OUT / 'dataset'
    data.mkdir(parents=True)

    for name in VERBATIM:
        shutil.copyfile(SRC / name, data / name)

    needed = set()
    for seq in read_jsonl(SRC / 'sequences.jsonl.gz'):
        needed.update(seq['event_uids'])
    n_runs = write_jsonl(data / 'runs.jsonl.gz',
                         ({k: r[k] for k in RUN_FIELDS} for r in read_jsonl(SRC / 'runs.jsonl.gz')))
    n_events = write_jsonl(data / 'events.jsonl.gz',
                           ({k: e[k] for k in EVENT_FIELDS}
                            for e in read_jsonl(SRC / 'events.jsonl.gz') if e['event_uid'] in needed))

    build = json.loads((SRC / 'build.json').read_text(encoding='utf-8'))
    build['source_roots'] = ['<redacted>' for _ in build.get('source_roots', [])]
    for key in ('input_manifest', 'output'):
        if build['parameters'].get(key):
            build['parameters'][key] = '<redacted>'
    build['public_derivative'] = {
        'of_dataset': NAME,
        'original_checksum_manifest_sha256': ORIGINAL_MANIFEST_SHA256,
        'note': 'runs/events reduced to loader fields; features and sequences are byte-identical to the original',
    }
    (data / 'build.json').write_text(json.dumps(build, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    files = sorted(p.name for p in data.iterdir())
    (data / 'SHA256SUMS.txt').write_text(''.join(f'{sha256(data / n)}  {n}\n' for n in files), encoding='ascii')

    ref = OUT / 'reference'
    ref.mkdir()
    shutil.copyfile(SPLITS, ref / 'splits.csv')
    shutil.copyfile(manifest, ref / 'original_dataset_SHA256SUMS.txt')

    derivation = {
        'dataset': NAME,
        'original_checksum_manifest_sha256': ORIGINAL_MANIFEST_SHA256,
        'public_checksum_manifest_sha256': sha256(data / 'SHA256SUMS.txt'),
        'split_sha256': SPLIT_SHA256,
        'files': {
            **{n: {'status': 'identical', 'sha256': original[n]} for n in VERBATIM},
            'runs.jsonl.gz': {'status': 'reduced', 'records': n_runs, 'fields': RUN_FIELDS,
                              'original_sha256': original['runs.jsonl.gz']},
            'events.jsonl.gz': {'status': 'reduced', 'records': n_events, 'fields': EVENT_FIELDS,
                                'rule': 'only events referenced by a system or related sequence',
                                'original_sha256': original['events.jsonl.gz']},
            'build.json': {'status': 'paths redacted', 'original_sha256': original['build.json']},
        },
        'not_published': ['manifest.csv', 'review_template.csv', 'REPORT.md',
                          'raw event_data, computer names, file paths, command lines, run metadata'],
    }
    (OUT / 'PUBLIC_DERIVATION.json').write_text(json.dumps(derivation, ensure_ascii=False, indent=2) + '\n',
                                                encoding='utf-8')
    print(json.dumps({'runs': n_runs, 'events': n_events, 'output': str(OUT)}, indent=2))


if __name__ == '__main__':
    main()
