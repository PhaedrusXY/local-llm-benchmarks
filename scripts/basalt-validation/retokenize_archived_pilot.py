"""Independently count the original pilot's saved visible response text without inference."""

import argparse
import csv
import json
from pathlib import Path

from benchmark_client import IndependentTokenizer


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def first_delta(path):
    with path.open('rb') as stream:
        for line in stream:
            if not line.startswith(b'data: {'):
                continue
            event = json.loads(line[5:])
            for choice in event.get('choices', []):
                delta = choice.get('delta') or {}
                thought = delta.get('reasoning_content') or delta.get('reasoning') or ''
                final = delta.get('content') or ''
                if thought or final:
                    return thought + final
    return ''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot', type=Path, required=True)
    parser.add_argument('--gguf', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for arm, provider in (('magnitude-dflash', 'magnitude'), ('basalt-official-dflash', 'basalt')):
        tokenizer = IndependentTokenizer(provider, args.pilot, args.gguf)
        for test_set in ('panel', 'probes', 'contexts'):
            source = args.pilot / 'results' / 'inference' / arm / test_set
            for folder in sorted(path.parent for path in source.glob('*/raw.json')):
                receipt, raw = read(folder / 'result.json'), read(folder / 'raw.json')
                message = raw['choices'][0]['message']
                thought = message.get('reasoning_content') or ''
                final = message.get('content') or ''
                thought_ids, thought_ok = tokenizer.encode(thought)
                final_ids, final_ok = tokenizer.encode(final)
                first_ids, _ = tokenizer.encode(first_delta(folder / 'wire.sse'))
                count = len(thought_ids) + len(final_ids)
                wall, ttft = receipt['elapsed_s'], receipt['client_ttft_s']
                native = raw['timings'] or {}
                api = raw['usage']['completion_tokens']
                rows.append({'arm': arm, 'set': test_set, 'task_id': receipt['task_id'],
                             'api_tokens': api, 'independent_tokens': count, 'token_gap': api-count,
                             'reasoning_tokens_visible': len(thought_ids), 'final_tokens_visible': len(final_ids),
                             'first_event_tokens': len(first_ids), 'roundtrip_ok': thought_ok and final_ok,
                             'wall_s': wall, 'ttft_s': ttft,
                             'completion_minus_ttft_s': wall-ttft if ttft is not None else None,
                             'native_predicted_tokens': native.get('predicted_n'), 'native_decode_ms': native.get('predicted_ms')})
    with args.output.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(f'Retokenized {len(rows)} archived requests with no new inference.')


if __name__ == '__main__':
    main()
