"""Export only numerical and categorical fields from saved local validation receipts."""

import argparse
import csv
import json
from pathlib import Path


PERF_ARMS = ('basalt-dflash', 'basalt-no-draft', 'magnitude-dflash')
FULL_ARMS = ('basalt-dflash-none', 'basalt-dflash-high')
PERF_TASKS = {'HumanEval/0', 'HumanEval/124', 'Mbpp/2', 'Mbpp/448', 'structured-inventory',
              'factual-json', 'factory', 'probe-structured', 'probe-prose', 'context-8192',
              'context-32768', 'conversation'}
NUMERIC_FIELDS = ('repeat', 'context_limit', 'max_tokens', 'wall_s', 'ttft_s',
                  'estimated_decode_s', 'http_status', 'proposed_tokens', 'accepted_tokens', 'rejected_tokens',
                  'native_prompt_tokens', 'native_prompt_ms', 'native_decode_tokens', 'native_decode_ms',
                  'cached_prompt_tokens', 'api_output_tokens', 'api_reasoning_tokens', 'independent_output_tokens',
                  'independent_reasoning_tokens', 'independent_final_tokens', 'independent_joined_tokens',
                  'first_event_visible_tokens', 'estimated_decode_tokens_after_first', 'api_minus_independent_tokens',
                  'external_e2e_tps', 'external_estimated_decode_tps', 'api_e2e_tps')
HARDWARE_FIELDS = ('sample_count', 'ram_gib_peak', 'ram_gib_mean', 'gpu_mib_peak', 'gpu_mib_mean',
                   'gpu_pct_peak', 'gpu_pct_mean', 'gpu_w_peak', 'gpu_w_mean', 'cpu_pct_peak', 'cpu_pct_mean')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def csv_file(path, rows):
    if not rows:
        return
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def json_file(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')


def category(value, allowed):
    if value not in allowed:
        raise ValueError('Unexpected categorical measurement')
    return value


def offset(row, field):
    return (row[field] - row['request_start_ns']) / 1e9 if row[field] is not None else None


def identity_summary(identity, folder, condition):
    result = {key: identity[key] for key in ('arm', 'phase', 'requested_effort', 'context', 'planned_requests',
                                             'plan_sha256', 'requested_sampling', 'tokenizer', 'timeout_seconds')}
    batches = [read(path)['batch_wall_s'] for path in folder.glob('batch-*.json')]
    result.update(condition=condition, batches=len(batches), batch_wall_s=sum(batches) if batches else None)
    return result


def failure_category(row):
    if row['request_status'] != 'completed':
        return row['request_status']
    if row['expanded_pass']:
        return 'expanded_pass'
    if not row['final_chars']:
        return 'no_final_at_cap' if row['finish_reason'] == 'length' else 'no_final'
    if not row['candidate_chars']:
        return 'empty_extraction'
    if row['finish_reason'] == 'length':
        return 'capped_and_failed'
    if 'timeout' in (row['base_status'], row['plus_status']):
        return 'evaluator_timeout'
    return 'expanded_tests_failed' if row['base_pass'] else 'original_tests_failed'


def measurements(row, arm, request):
    error = row.get('error')
    status = ('timeout' if error and 'timeout' in error['type'].lower() else
              'transport_error' if error else 'completed')
    result = {'condition': arm, 'task_id': row['task_id'],
              'category': category(row['category'], {'coding', 'structured', 'math', 'long-context', 'conversation', 'creative'}),
              'set': category(row['set'], {'original-panel', 'supplemental', 'evalplus'}),
              'effort': category(row['reasoning_effort'], {'none', 'off', 'low', 'high', 'xhigh', 'max'}),
              'finish_reason': category(row['finish_reason'], {'stop', 'length', 'tool_calls', None}),
              'request_status': status, 'done_marker': bool(row['done_marker']),
              'primary_comparison': arm != 'magnitude-dflash' or row['repeat'] == 1,
              'tokenizer_roundtrip_ok': bool(row['tokenizer_roundtrip_ok']),
              'token_method': category(row['independent_token_method'], {'emitted_ids', 'separate_channel_retokenization'}),
              'emitted_ids_decode_matches_visible': row.get('emitted_ids_decode_matches_visible'),
              'prompt_tokens_api': (row.get('usage') or {}).get('prompt_tokens'),
              'last_generated_offset_s': offset(row, 'last_generated_ns'),
              'last_content_offset_s': offset(row, 'last_content_ns'),
              'last_reasoning_offset_s': offset(row, 'last_reasoning_ns')}
    result.update({field: row[field] for field in NUMERIC_FIELDS})
    result.update({field: request[field] for field in ('temperature', 'top_p', 'top_k', 'min_p',
                                                       'presence_penalty', 'repeat_penalty', 'seed')})
    hardware = row['hardware']
    result['hardware_sample_scope'] = category(hardware['sample_scope'], {'within_request', 'nearest_sample', 'unavailable'})
    result.update({field: hardware[field] for field in HARDWARE_FIELDS})
    return result


def export(root, dest, allow_partial=False):
    dest.mkdir(parents=True, exist_ok=True)
    performance = []
    identities = []
    for arm in PERF_ARMS:
        folder = root / 'performance' / arm
        if not (folder / 'identity.json').exists():
            if allow_partial:
                continue
            raise ValueError(f'Missing measured arm {arm}')
        identity = read(folder / 'identity.json')
        receipts = [(read(path), read(path.parent / 'request.json')) for path in sorted(folder.glob('repeat-*/*/result.json'))]
        rows = [row for row, _ in receipts]
        curtailed = arm == 'magnitude-dflash' and (root / 'magnitude-scope-change.json').exists()
        if curtailed:
            first = [row for row in rows if row['repeat'] == 1]
            if len(first) != len(PERF_TASKS) or {row['task_id'] for row in first} != PERF_TASKS:
                raise ValueError('The explicitly reduced Magnitude comparison still requires its complete first round')
        elif not allow_partial and len(rows) != 36:
            raise ValueError(f'Incomplete performance arm {arm}')
        for row, request in receipts:
            assert row['task_id'] in PERF_TASKS
            performance.append(measurements(row, arm, request))
        identities.append(identity_summary(identity, folder, arm))
    csv_file(dest / 'performance-tasks.csv', performance)

    full = []
    for arm in FULL_ARMS:
        folder = root / 'evalplus' / arm
        grade_path = root / 'grading' / arm / 'outcomes.json'
        if not grade_path.exists():
            continue
        identity = read(folder / 'identity.json')
        grades = {row['task_id']: row for row in read(grade_path)}
        if len(grades) != 542:
            raise ValueError(f'Incomplete official grades for {arm}')
        if len(list(folder.glob('requests/*/result.json'))) != 542:
            raise ValueError(f'Incomplete records for {arm}')
        for task_id in sorted(grades):
            assert task_id.startswith(('HumanEval/', 'Mbpp/')) and task_id.split('/')[-1].isdigit()
            request_folder = folder / 'requests' / task_id.replace('/', '_')
            row = read(request_folder / 'result.json')
            grade = grades[task_id]
            assert row['task_id'] == task_id
            result = measurements(row, arm, read(request_folder / 'request.json'))
            result.update(suite=category(grade['suite'], {'humaneval', 'mbpp'}),
                          base_status=category(grade['base_status'], {'pass', 'fail', 'timeout'}),
                          plus_status=category(grade['plus_status'], {'pass', 'fail', 'timeout'}),
                          base_pass=grade['base_pass'], expanded_pass=grade['expanded_pass'],
                          parse_status=grade['parse_status'], final_chars=grade['final_chars'],
                          candidate_chars=grade['candidate_chars'])
            result['failure_category'] = failure_category(result)
            full.append(result)
        identities.append(identity_summary(identity, folder, arm))
    csv_file(dest / 'evalplus-tasks.csv', full)
    json_file(dest / 'run-configurations.json', identities)
    print(f'Exported {len(performance)} performance and {len(full)} officially graded EvalPlus rows.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--destination', type=Path, required=True)
    parser.add_argument('--allow-partial', action='store_true')
    args = parser.parse_args()
    export(args.archive, args.destination, args.allow_partial)
