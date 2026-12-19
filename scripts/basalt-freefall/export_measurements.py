"""Export numerical measurements from a local archived Basalt/Freefall experiment.

This reads only the aggregate receipts and timing/sensor data. Response text,
prompts, application state, screenshots, paths, identities and error strings
are deliberately excluded from the output.
"""

import argparse
import csv
import json
from pathlib import Path


RAW_TASK_FIELDS = (
    'arm', 'set', 'task', 'kind', 'effort', 'finish', 'wall_s', 'ttft_s',
    'first_final_s', 'prompt_tokens', 'completion_tokens', 'native_prompt_n',
    'native_prompt_ms', 'native_decode_n', 'native_decode_ms', 'native_prompt_tps',
    'native_decode_tps', 'draft_n', 'draft_accepted', 'strict_json_pass',
    'vision_semantic_pass', 'sensor_count',
)
CODING_FIELDS = ('arm', 'task', 'parse_status', 'finish_reason', 'base_status',
                 'plus_status', 'base_pass', 'expanded_pass')
UI_FIELDS = ('run_id', 'task', 'provider', 'completed_correctly', 'client_exit',
             'client_elapsed_seconds', 'planned_mutating_actions',
             'acknowledged_commands', 'failed_command_acks', 'non_loopback_observed',
             'peak_system_ram_gib', 'peak_gpu_mib')
SENSOR_FIELDS = ('ram_gib', 'ram_available_gib', 'cpu_pct', 'gpu_mib', 'gpu_pct',
                 'gpu_w', 'gpu_limit_w')
ARMS = {'basalt-converted-ram', 'basalt-official-dflash',
        'basalt-official-dflash-cache', 'basalt-official-dflash-repeat',
        'basalt-official-direct-dflash', 'basalt-official-mtp',
        'basalt-official-no-draft', 'magnitude-dflash', 'magnitude-no-draft',
        'ollama-bonsai'}
SETS = {'contexts', 'panel', 'probes', 'vision'}
TASKS = {'HumanEval/0', 'HumanEval/124', 'Mbpp/2', 'Mbpp/448', 'factory',
         'factual-json', 'structured-inventory', 'probe-prose', 'probe-structured',
         'vision-blue-red', 'vision-red-blue', 'context-4096', 'context-8192',
         'context-16384', 'context-32768'}
UI_TASKS = {'files', 'form', 'note', 'sheet', 'voice', 'workflow', 'calculator',
            'web', 'excel', 'explorer', 'notepad'}


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def number(value):
    if value in ('', None):
        return ''
    return float(value) if '.' in str(value) or 'e' in str(value).lower() else int(value)


def boolean(value):
    if value == '':
        return ''
    if value not in ('True', 'False'):
        raise ValueError('Unexpected boolean value')
    return value == 'True'


def export(source, dest):
    dest.mkdir(parents=True, exist_ok=True)
    metadata = {}
    sensors = []
    for receipt in sorted((source / 'inference').glob('*/*/summary.json')):
        arm, test_set = receipt.parent.parent.name, receipt.parent.name
        assert arm in ARMS and test_set in SETS
        for task in read_json(receipt)['results']:
            assert task['task_id'] in TASKS
            metadata[(arm, test_set, task['task_id'])] = (
                task['max_tokens'], (task.get('usage') or {}).get('prompt_tokens_details', {}).get('cached_tokens'),
            )
        for i, line in enumerate((receipt.parent / 'hardware.jsonl').read_text().splitlines()):
            sample = json.loads(line)
            sensors.append({'arm': arm, 'set': test_set, 'sample': i,
                            **{field: number(sample.get(field)) for field in SENSOR_FIELDS}})

    rows = []
    for raw in read_csv(source / 'inference-tasks.csv'):
        assert raw['arm'] in ARMS and raw['set'] in SETS and raw['task'] in TASKS
        assert raw['kind'] in ('coding', 'factory', 'json', 'speed')
        assert raw['effort'] in ('none', 'off', 'low', 'xhigh')
        assert raw['finish'] in ('stop', 'length', '')
        row = {field: raw[field] for field in RAW_TASK_FIELDS[:6]}
        for field in RAW_TASK_FIELDS[6:]:
            row[field] = boolean(raw[field]) if field.endswith('_pass') else number(raw[field])
        cap, cached = metadata[(raw['arm'], raw['set'], raw['task'])]
        row.update(api_completed=not bool(raw['error']), max_tokens=cap,
                   cached_prompt_tokens=number(cached))
        rows.append(row)
    write_csv(dest / 'inference-tasks.csv', rows)
    write_csv(dest / 'hardware-samples.csv', sensors)

    coding = []
    for raw in read_csv(source / 'coding-summary.csv'):
        assert raw['arm'] in ARMS and raw['task'] in TASKS
        assert raw['parse_status'] in ('ok', 'error')
        assert raw['finish_reason'] in ('stop', 'length', '')
        assert raw['base_status'] in ('pass', 'fail', 'timeout', '')
        assert raw['plus_status'] in ('pass', 'fail', 'timeout', '')
        coding.append({field: boolean(raw[field]) if field.endswith('_pass') else raw[field]
                       for field in CODING_FIELDS})
    write_csv(dest / 'coding-outcomes.csv', coding)

    ui = []
    statuses = {"['done']": 'done', "['stopped']": 'stopped', "['max_turns']": 'max_turns', '': ''}
    for raw in read_csv(source / 'freefall-summary.csv'):
        provider, task, run_id = raw['provider'], raw['task'], raw['run_id']
        assert provider in ('basalt', 'magnitude', 'ollama') and task in UI_TASKS
        assert run_id in {f'{provider}-{prefix}-{task}' for prefix in ('local', 'app', 'retry')} | {
            'basalt-app-notepad-retry', 'basalt-app-explorer-retry'}
        info = {field: raw[field] for field in UI_FIELDS[:3]}
        for field in UI_FIELDS[3:]:
            info[field] = boolean(raw[field]) if field in ('completed_correctly', 'non_loopback_observed') else number(raw[field])
        status = statuses[raw['run_status']]
        if not status and task == 'explorer':
            status = 'target_guard_refused'
        elif not status and task == 'notepad':
            status = 'focus_guard_refused' if run_id.endswith('-retry') else 'isolation_guard_refused'
        group = ('matched' if provider in ('basalt', 'magnitude') and
                 task in ('files', 'form', 'note', 'sheet', 'voice', 'workflow', 'calculator', 'web') and
                 '-retry-' not in run_id else 'supplemental')
        info.update(status=status, group=group,
                    end_to_end_seconds=number(raw['elapsed_seconds_including_fixture'] or raw['elapsed_including_setup_seconds']))
        ui.append(info)
    write_csv(dest / 'freefall-outcomes.csv', ui)

    voice = read_json(source / 'voice-transcript.json')
    handshake = read_json(source / 'freefall-mcp-handshake.json')
    scales = read_json(source / 'converted-nvfp4-scale-verification.json')
    write_json(dest / 'additional-checks.json', {
        'voice': {key: voice[key] for key in ('audio_seconds', 'elapsed_seconds', 'exact_normalized')},
        'mcp': {'protocol': handshake['protocol'], 'tool_count': len(handshake['tools']),
                'desktop_attached': handshake['desktop_attached']},
        'scale_repair': {key: scales[key] for key in (
            'verified_expert_payloads', 'expert_bytes_sha256', 'verified_weight_scales',
            'scale_tail_sha256', 'ignored_input_scales', 'input_scale_min', 'input_scale_max',
            'pack_bytes', 'unchanged_other_sections')},
    })


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Archived results directory')
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    export(args.source, args.destination)
