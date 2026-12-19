"""Rebuild the original 542 EvalPlus prompts from the official frozen datasets."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path


EXPECTED_SHA256 = '3c49abf79de86eb829efd386678df7cacf1bcab721431c9a3f63ca4da4b11aa2'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def prepare(data_dir, protocol_file, destination):
    protocol = json.loads(protocol_file.read_text(encoding='utf-8-sig'))
    instruction = 'Please provide a self-contained Python script that solves the following problem in a markdown code block:'
    prompts = []
    for suite, name in (('humaneval', 'HumanEvalPlus'), ('mbpp', 'MbppPlus')):
        spec = protocol['datasets'][suite]
        packed = (data_dir / (name + '.jsonl.gz')).read_bytes()
        if sha(packed) != spec['gzip_sha256']:
            raise ValueError('Official compressed dataset hash mismatch')
        raw = gzip.decompress(packed)
        if sha(raw) != spec['jsonl_sha256']:
            raise ValueError('Official dataset hash mismatch')
        rows = sorted((json.loads(line) for line in raw.splitlines() if line), key=lambda row: int(row['task_id'].split('/')[1]))
        if [row['task_id'] for row in rows] != spec['task_ids']:
            raise ValueError('Frozen task ordering mismatch')
        for row in rows:
            prompts.append({'suite': suite, 'task_id': row['task_id'], 'entry_point': row['entry_point'],
                            'messages': [{'role': 'user', 'content': instruction + '\n```python\n' + row['prompt'].strip() + '\n```'}]})
    # The December 11 archive was written by Python on Windows with CRLF line endings.
    data = (json.dumps(prompts, indent=2, ensure_ascii=False) + '\n').replace('\n', '\r\n').encode('utf-8')
    if sha(data) != EXPECTED_SHA256:
        raise ValueError('Reconstructed frozen prompt file hash mismatch')
    if destination.exists():
        raise FileExistsError('Choose a fresh destination')
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    print(f'Reconstructed {len(prompts)} exact prompts, SHA-256 {sha(data)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--datasets', type=Path, required=True)
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.datasets, args.protocol, args.output)
