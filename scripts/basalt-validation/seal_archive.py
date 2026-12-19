"""Verify and seal complete validation receipts without changing their contents."""

import argparse
import hashlib
import json
from pathlib import Path


CONDITIONS = ('basalt-dflash-none', 'basalt-dflash-high')
RESPONSE_FILES = ('request.json', 'raw.json', 'wire.sse', 'event-timing.jsonl',
                  'content.txt', 'reasoning.txt', 'result.json')


def sha_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while data := stream.read(1024 * 1024):
            digest.update(data)
    return digest.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    args = parser.parse_args()
    root = args.archive.resolve()
    indexed = []
    counts = {}
    for condition in CONDITIONS:
        run = root / 'evalplus' / condition
        plan = read(run / 'plan.json')
        expected = {task['id'] for task in plan}
        if len(plan) != 542 or len(expected) != 542 or not (run / 'generation-complete.json').is_file():
            raise ValueError(f'Incomplete frozen run: {condition}')
        receipts = sorted(run.glob('requests/*/result.json'))
        if len(receipts) != 542:
            raise ValueError(f'Unexpected result count: {condition}')
        seen = set()
        for receipt in receipts:
            row = read(receipt)
            seen.add(row['task_id'])
            for name in RESPONSE_FILES + ('candidate.py', 'extraction.json', 'extracted-final.txt'):
                file = receipt.parent / name
                if not file.is_file():
                    raise ValueError(f'Missing saved artifact: {condition}/{row["task_id"]}/{name}')
                indexed.append(file)
            extraction = read(receipt.parent / 'extraction.json')
            if sha_file(receipt.parent / 'raw.json') != extraction['raw_response_sha256'] or sha_file(receipt.parent / 'candidate.py') != extraction['candidate_sha256']:
                raise ValueError('Candidate or source response differs from the graded extraction')
        if seen != expected:
            raise ValueError(f'Incorrect scored task set: {condition}')
        counts[condition] = len(seen)
        indexed.extend([run / 'identity.json', run / 'plan.json', run / 'generation-complete.json'])
        indexed.extend(run.glob('hardware-*.jsonl'))
        indexed.extend(run.glob('batch-*.json'))
    for folder in ('performance', 'grading', 'community', 'logs'):
        indexed.extend(path for path in (root / folder).rglob('*') if path.is_file())
    indexed.extend(path for path in root.glob('magnitude-*.json') if path.is_file())
    indexed = sorted(set(indexed))
    output = root / 'artifact-index.sha256'
    if output.exists():
        raise FileExistsError('Archive has already been sealed; use a separate verification index')
    with output.open('x', encoding='utf-8', newline='\n') as stream:
        for file in indexed:
            stream.write(f'{sha_file(file)}  {file.relative_to(root).as_posix()}\n')
    summary = {'verified_full_evalplus_responses': counts, 'indexed_files': len(indexed),
               'index_sha256': sha_file(output), 'index': output.name}
    (root / 'archive-integrity.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
