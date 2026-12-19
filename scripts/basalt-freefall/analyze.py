"""Compute the published comparison from text-free archived measurements."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median


DEFAULT_DATA = Path(__file__).resolve().parents[2] / 'results' / 'basalt-freefall-20261219'


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def values(rows, field):
    return [float(row[field]) for row in rows if row[field] != '']


def total(rows, field):
    return sum(values(rows, field))


def count_pass(rows, field):
    return [sum(row[field] == 'True' for row in rows), sum(bool(row[field]) for row in rows)]


def ratio(a, b):
    return a / b if b else None


def aggregate(rows, field, operation):
    observed = values(rows, field)
    return operation(observed) if observed else None


def group_rows(rows, *fields):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[field] for field in fields)].append(row)
    return groups


def summarize(data):
    tasks = read_csv(data / 'inference-tasks.csv')
    hardware = group_rows(read_csv(data / 'hardware-samples.csv'), 'arm', 'set')
    inference = []
    for (arm, test_set), rows in sorted(group_rows(tasks, 'arm', 'set').items()):
        good = [row for row in rows if row['api_completed'] == 'True']
        samples = hardware[(arm, test_set)]
        wall_s = total(good, 'wall_s')
        gpu_power = aggregate(samples, 'gpu_w', mean)
        prompt = [row for row in good if row['native_prompt_n'] and row['native_prompt_ms']]
        decode = [row for row in good if row['native_decode_n'] and row['native_decode_ms']]
        inference.append({
            'arm': arm, 'set': test_set, 'attempted': len(rows), 'api_completed': len(good),
            'wall_s': wall_s, 'prompt_tokens': int(total(good, 'prompt_tokens')),
            'completion_tokens': int(total(good, 'completion_tokens')),
            'pooled_prompt_tps': ratio(1000 * total(prompt, 'native_prompt_n'), total(prompt, 'native_prompt_ms')),
            'pooled_decode_tps': ratio(1000 * total(decode, 'native_decode_n'), total(decode, 'native_decode_ms')),
            'wall_tokens_per_s': ratio(total(good, 'completion_tokens'), wall_s),
            'median_ttft_s': aggregate(good, 'ttft_s', median),
            'draft_n': int(total(good, 'draft_n')), 'draft_accepted': int(total(good, 'draft_accepted')),
            'draft_acceptance': ratio(total(good, 'draft_accepted'), total(good, 'draft_n')),
            'cap_finishes': sum(row['finish'] == 'length' for row in rows),
            'strict_json': count_pass(good, 'strict_json_pass'),
            'vision_semantic': count_pass(good, 'vision_semantic_pass'),
            'gpu_mib_peak': aggregate(samples, 'gpu_mib', max),
            'ram_gib_peak': aggregate(samples, 'ram_gib', max),
            'cpu_pct_median': aggregate(samples, 'cpu_pct', median),
            'gpu_pct_median': aggregate(samples, 'gpu_pct', median),
            'gpu_w_mean': gpu_power,
            'gpu_wh_approx': None if gpu_power is None else gpu_power * wall_s / 3600,
            'sensor_count': len(samples),
        })

    coding = []
    for (arm,), rows in sorted(group_rows(read_csv(data / 'coding-outcomes.csv'), 'arm').items()):
        coding.append({'arm': arm, 'base': count_pass(rows, 'base_pass'),
                       'expanded': count_pass(rows, 'expanded_pass')})

    ui_rows = read_csv(data / 'freefall-outcomes.csv')
    ui = []
    for provider in ('magnitude', 'basalt', 'ollama'):
        rows = [row for row in ui_rows if row['provider'] == provider and
                (row['group'] == 'matched' or (provider == 'ollama' and '-local-' in row['run_id']))]
        ui.append({'provider': provider, 'correct': count_pass(rows, 'completed_correctly'),
                   'client_seconds': total(rows, 'client_elapsed_seconds'),
                   'acknowledgements': [int(total(rows, 'acknowledged_commands')),
                                        int(total(rows, 'acknowledged_commands') + total(rows, 'failed_command_acks'))],
                   'peak_system_ram_gib': aggregate(rows, 'peak_system_ram_gib', max),
                   'peak_gpu_mib': aggregate(rows, 'peak_gpu_mib', max)})

    assert len(inference) == 21 and len(tasks) == 52 and len(ui_rows) == 25
    assert sum(group['base'][1] for group in coding) == 10
    return {'inference': inference, 'coding': coding, 'desktop': ui}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DEFAULT_DATA)
    parser.add_argument('--output', type=Path, help='Also write the summary JSON to this path')
    args = parser.parse_args()
    summary = json.dumps(summarize(args.data), indent=2) + '\n'
    if args.output:
        args.output.write_text(summary, encoding='utf-8')
    else:
        print(summary, end='')


if __name__ == '__main__':
    main()
