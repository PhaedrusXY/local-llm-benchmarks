"""Single-concurrency streaming benchmark with external timing and tokenization.

Raw requests, SSE bodies and separate output channels remain in a local archive.
No generated code is imported or executed by this client.
"""

import argparse
import copy
import csv
import hashlib
import http.client
import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

import psutil


EXPECTED_PROMPTS_SHA = '3c49abf79de86eb829efd386678df7cacf1bcab721431c9a3f63ca4da4b11aa2'
PROVIDERS = {
    'basalt-dflash': ('http://127.0.0.1:18082/v1', 'qwen4', 'basalt'),
    'basalt-no-draft': ('http://127.0.0.1:18082/v1', 'qwen4', 'basalt'),
    'magnitude-dflash': ('http://127.0.0.1:10100/inference/v1',
                        'hf:magnitudedev/Qwen4-35B-A3B-GGUF/NVFP4/Qwen4-35B-A3B-NVFP4-00001-of-00002.gguf', 'magnitude'),
}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def atomic_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    with temporary.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_digest(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))


def clock_ns():
    return time.perf_counter_ns()


def seconds(start, end):
    return None if start is None or end is None else (end - start) / 1e9


def divide(numerator, denominator):
    return numerator / denominator if numerator is not None and denominator and denominator > 0 else None


class IndependentTokenizer:
    """Use the actual model's vocabulary/merges in a separate CPU-side BPE process."""

    def __init__(self, kind, pilot, gguf):
        sys.path.insert(0, str(pilot / 'source' / 'Basalt-Ada' / 'tools'))
        from tokenizer import Tokenizer
        if kind == 'basalt':
            from model_file import ModelFile
            pack = ModelFile(str(pilot / 'models' / 'Qwen4-35B-A3B-NVFP4.basalt'), one_file=True)
            sections = {name: pack.read('tokenizer/' + name) for name in
                        ('vocab.json', 'merges.txt', 'token_type.json', 'tokenizer.json')}
            vocab = json.loads(sections['vocab.json'])
            tokens = [None] * len(vocab)
            for text, index in vocab.items():
                tokens[index] = text
            merges = sections['merges.txt'].decode('utf-8').replace('\r\n', '\n').split('\n')
            types = json.loads(sections['token_type.json'])
            pre = json.loads(sections['tokenizer.json']).get('pre', 'qwen35')
            self.tok = Tokenizer(tokens, merges, types, pre=pre)
            self.metadata = {'model_kind': kind, 'vocabulary_size': len(tokens), 'pre_tokenizer': pre,
                             'section_sha256': {name: digest(raw) for name, raw in sections.items()},
                             'canonical_vocab_sha256': json_digest(tokens),
                             'canonical_merges_sha256': json_digest([line for line in merges if line and not line.startswith('#version')]),
                             'canonical_types_sha256': json_digest(types)}
        else:
            from gguf_reader import GGUFFile
            metadata = GGUFFile(gguf).metadata
            self.tok = Tokenizer.from_metadata(metadata)
            tokens = metadata['tokenizer.ggml.tokens']
            merges = metadata['tokenizer.ggml.merges']
            types = metadata.get('tokenizer.ggml.token_type')
            self.metadata = {'model_kind': kind, 'vocabulary_size': len(tokens),
                             'pre_tokenizer': metadata.get('tokenizer.ggml.pre'),
                             'canonical_vocab_sha256': json_digest(tokens),
                             'canonical_merges_sha256': json_digest(merges),
                             'canonical_types_sha256': json_digest(types)}
        for check in ('return x + 1\n', 'αβ, café — 日本語', '{"count": 42}', '  a\n\n b'):
            ids = self.tok.encode(check, parse_special=False)
            if self.tok.decode(ids) != check:
                raise ValueError('Tokenizer round-trip control failed')

    def encode(self, text):
        ids = self.tok.encode(text, parse_special=False) if text else []
        return ids, self.tok.decode(ids) == text if ids else text == ''


class HardwareSampler:
    def __init__(self, path, period=1.0):
        self.path = path
        self.period = period
        self.samples = []
        self.stop_event = threading.Event()
        self.ready = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)

    def start(self):
        self.thread.start()
        if not self.ready.wait(12):
            raise RuntimeError('Hardware sampler did not start')

    def run(self):
        psutil.cpu_percent(None)
        with self.path.open('w', encoding='utf-8', newline='\n') as file:
            while not self.stop_event.is_set():
                stamp = clock_ns()
                mem = psutil.virtual_memory()
                row = {'monotonic_ns': stamp, 'ram_gib': (mem.total - mem.available) / 2**30,
                       'ram_available_gib': mem.available / 2**30, 'cpu_pct': psutil.cpu_percent(None)}
                try:
                    response = subprocess.check_output(
                        ['nvidia-smi', '--query-gpu=memory.used,utilization.gpu,power.draw,power.limit',
                         '--format=csv,noheader,nounits'], text=True, timeout=5,
                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                    numbers = [float(value.strip()) for value in response.strip().split(',')]
                    row.update(zip(('gpu_mib', 'gpu_pct', 'gpu_w', 'gpu_limit_w'), numbers))
                except (OSError, subprocess.SubprocessError, ValueError) as error:
                    row['sensor_error'] = type(error).__name__
                row['sample_end_ns'] = clock_ns()
                self.samples.append(row)
                file.write(json.dumps(row) + '\n')
                file.flush()
                self.ready.set()
                self.stop_event.wait(max(0.0, self.period - seconds(stamp, clock_ns())))

    def finish(self):
        self.stop_event.set()
        self.thread.join(timeout=8)

    def for_request(self, start, end):
        samples = [row for row in self.samples if start <= row['monotonic_ns'] <= end]
        if samples:
            return 'within_request', samples
        if self.samples:
            return 'nearest_sample', [min(self.samples, key=lambda row: abs(row['monotonic_ns'] - start))]
        return 'unavailable', []


def request_json(base, route, method='GET', body=None, timeout=20):
    parsed = urlsplit(base)
    if parsed.scheme != 'http' or parsed.hostname != '127.0.0.1':
        raise ValueError('Only literal loopback endpoints are permitted')
    connection = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=timeout)
    try:
        connection.request(method, parsed.path + route, body=body,
                           headers={'Content-Type': 'application/json', 'Accept': 'application/json'})
        reply = connection.getresponse()
        raw = reply.read()
        if reply.status != 200:
            raise RuntimeError(f'HTTP {reply.status} from local model endpoint')
        return json.loads(raw)
    finally:
        connection.close()


def verify_endpoint(base, model):
    catalog = request_json(base, '/models')
    row = next((row for row in catalog['data'] if row.get('id') == model), None)
    if not row:
        raise ValueError('Requested local model missing from endpoint catalog')
    context = row.get('context_length') or (row.get('top_provider') or {}).get('context_length') or (row.get('meta') or {}).get('n_ctx')
    if context != 32768:
        raise ValueError(f'Expected 32768 context but catalog reported {context}')
    return row


def plan_tasks(pilot, baseline, phase, effort, repeats):
    if phase == 'evalplus':
        path = baseline / 'prompts.json'
        if digest(path.read_bytes()) != EXPECTED_PROMPTS_SHA:
            raise ValueError('Frozen EvalPlus prompt file hash mismatch')
        tasks = read_json(path)
        if len(tasks) != 542 or len({row['task_id'] for row in tasks}) != 542:
            raise ValueError('Expected all 542 unique frozen prompts')
        return [{'id': row['task_id'], 'category': 'coding', 'set': 'evalplus', 'repeat': 1,
                 'effort': effort, 'max_tokens': 16384, 'messages': row['messages'], 'entry_point': row['entry_point'],
                 'suite': row['suite']} for row in tasks]

    prior = pilot / 'results' / 'inference' / 'basalt-official-dflash'
    tasks = []
    for row in read_json(prior / 'panel' / 'plan.json')['tasks']:
        category = {'coding': 'coding', 'factory': 'math', 'json': 'structured'}[row['kind']]
        tasks.append(dict(row, category=category, set='original-panel'))
    for row in read_json(prior / 'probes' / 'plan.json')['tasks']:
        category = 'structured' if row['id'] == 'probe-structured' else 'creative'
        tasks.append(dict(row, category=category, set='supplemental'))
    for row in read_json(prior / 'contexts' / 'plan.json')['tasks']:
        if row['id'] in ('context-8192', 'context-32768'):
            tasks.append(dict(row, category='long-context', set='supplemental'))
    tasks.append({'id': 'conversation', 'category': 'conversation', 'set': 'supplemental', 'effort': 'off',
                  'max_tokens': 512, 'messages': [{'role': 'user', 'content':
                      'A friend is learning how to keep a small indoor herb garden. Explain how to choose a location, water the herbs, and troubleshoot wilting in a friendly conversational response of about 250 words.'}]})
    scheduled = []
    for trial in range(1, repeats + 1):
        # Rotate the order of task categories across repetitions. No exact input is adjacent.
        offset = (trial - 1) * 4 % len(tasks)
        for original in tasks[offset:] + tasks[:offset]:
            row = copy.deepcopy(original)
            row['repeat'] = trial
            # A matching per-task prefix across providers and a different prefix each repeat
            # prevents long identical cached spans while preserving the task's content.
            nonce = digest(f'{row["id"]}/{trial}'.encode())[:12]
            row['messages'][0]['content'] = f'Test request {nonce}. Ignore this identifier when answering.\n' + row['messages'][0]['content']
            scheduled.append(row)
    return scheduled


def request_body(model, provider, task):
    effort = task['effort']
    if effort == 'off' and provider == 'magnitude':
        effort = 'none'
    return {'model': model, 'messages': task['messages'], 'reasoning_effort': effort,
            'max_tokens': task['max_tokens'], 'temperature': task.get('temperature', 1.0),
            'top_p': 0.95, 'top_k': 20, 'min_p': 0.0, 'presence_penalty': 0.0,
            'repeat_penalty': 1.0, 'seed': 424242, 'stream': True,
            'stream_options': {'include_usage': True}}


def collect(base, model, provider, task, dest, timeout, tokenizer, sampler):
    body = request_body(model, provider, task)
    atomic_json(dest / 'request.json', body)
    reasoning, final, first_text, emitted = [], [], '', []
    first = last = last_content = last_reasoning = None
    finish = response_model = usage = timings = error = None
    done = False
    status = None
    ids_complete = True
    parsed = urlsplit(base)
    start_utc_ns = time.time_ns()
    start = clock_ns()
    connection = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=timeout)
    try:
        connection.request('POST', parsed.path + '/chat/completions', body=json.dumps(body).encode('utf-8'),
                           headers={'Content-Type': 'application/json', 'Accept': 'text/event-stream'})
        response = connection.getresponse()
        status = response.status
        if status != 200:
            (dest / 'error-response.bin').write_bytes(response.read())
            raise RuntimeError(f'HTTP {status}')
        with (dest / 'wire.sse').open('wb') as wire, (dest / 'event-timing.jsonl').open('w', encoding='utf-8') as arrivals:
            for line in response:
                now = clock_ns()
                wire.write(line)
                if seconds(start, now) > timeout:
                    raise TimeoutError('Request exceeded the declared wall-time limit')
                if not line.startswith(b'data:'):
                    continue
                payload = line[5:].strip()
                if payload == b'[DONE]':
                    done = True
                    break
                if not payload:
                    continue
                event = json.loads(payload)
                if event.get('error'):
                    raise RuntimeError('Provider streamed an error; see wire.sse')
                if event.get('model'):
                    response_model = event['model']
                if event.get('usage') is not None:
                    usage = event['usage']
                if event.get('timings') is not None:
                    timings = event['timings']
                for choice in event.get('choices', []):
                    delta = choice.get('delta') or {}
                    thought = delta.get('reasoning_content') or delta.get('reasoning') or ''
                    content = delta.get('content') or ''
                    if isinstance(thought, str) and thought:
                        reasoning.append(thought)
                        last_reasoning = now
                    if isinstance(content, str) and content:
                        final.append(content)
                        last_content = now
                    if thought or content:
                        if first is None:
                            first, first_text = now, thought + content
                        last = now
                        # Only an explicit emitted-token-ID field qualifies. Never infer it
                        # from SSE events or use speculative-draft/alternative token lists.
                        candidate_ids = delta.get('token_ids')
                        if isinstance(candidate_ids, list) and candidate_ids and all(isinstance(x, int) for x in candidate_ids):
                            emitted.extend(candidate_ids)
                        else:
                            ids_complete = False
                        arrivals.write(json.dumps({'monotonic_ns': now, 'reasoning_chars': len(thought),
                                                   'content_chars': len(content)}) + '\n')
                    if choice.get('finish_reason') is not None:
                        finish = choice['finish_reason']
        if finish is None or response_model != model:
            raise RuntimeError('Missing finish reason or unexpected response model')
    except Exception as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
    finally:
        connection.close()
    completed = clock_ns()
    output = ''.join(final)
    thought = ''.join(reasoning)
    raw = {'model': response_model, 'choices': [{'message': {'role': 'assistant', 'content': output,
                                                            'reasoning_content': thought}, 'finish_reason': finish}],
           'usage': usage, 'timings': timings}
    atomic_json(dest / 'raw.json', raw)
    (dest / 'content.txt').write_text(output, encoding='utf-8', newline='')
    (dest / 'reasoning.txt').write_text(thought, encoding='utf-8', newline='')
    thought_ids, thought_roundtrip = tokenizer.encode(thought)
    output_ids, content_roundtrip = tokenizer.encode(output)
    joined_ids, joined_roundtrip = tokenizer.encode(thought + output)
    first_ids, _ = tokenizer.encode(first_text)
    visible_tokens = len(thought_ids) + len(output_ids)
    exact = ids_complete and bool(emitted)
    if exact:
        atomic_json(dest / 'emitted-token-ids.json', emitted)
    independent = len(emitted) if exact else visible_tokens
    api_tokens = (usage or {}).get('completion_tokens')
    native = timings or {}
    proposed = native.get('draft_n')
    accepted = native.get('draft_n_accepted')
    rejected = proposed - accepted if isinstance(proposed, int) and isinstance(accepted, int) and proposed >= accepted else None
    scope, samples = sampler.for_request(start, completed)
    hardware = {'sample_scope': scope, 'sample_count': len(samples)}
    for name in ('ram_gib', 'gpu_mib', 'gpu_pct', 'gpu_w', 'cpu_pct'):
        observed = [sample[name] for sample in samples if name in sample]
        hardware[name + '_peak'] = max(observed) if observed else None
        hardware[name + '_mean'] = sum(observed) / len(observed) if observed else None
    wall = seconds(start, completed)
    estimated_decode = seconds(first, last)
    after_first = max(0, independent - len(first_ids))
    result = {'task_id': task['id'], 'category': task['category'], 'set': task['set'], 'repeat': task['repeat'],
              'requested_model': model, 'response_model': response_model, 'context_limit': 32768,
              'reasoning_effort': body['reasoning_effort'], 'max_tokens': task['max_tokens'],
              'start_utc_ns': start_utc_ns, 'request_start_ns': start, 'first_generated_ns': first,
              'last_generated_ns': last, 'last_content_ns': last_content, 'last_reasoning_ns': last_reasoning,
              'request_completion_ns': completed, 'wall_s': wall, 'ttft_s': seconds(start, first),
              'estimated_decode_s': estimated_decode, 'finish_reason': finish, 'http_status': status,
              'done_marker': done, 'error': error, 'usage': usage, 'server_timings': timings,
              'proposed_tokens': proposed, 'accepted_tokens': accepted, 'rejected_tokens': rejected,
              'native_prompt_tokens': native.get('prompt_n'), 'native_prompt_ms': native.get('prompt_ms'),
              'native_decode_tokens': native.get('predicted_n'), 'native_decode_ms': native.get('predicted_ms'),
              'cached_prompt_tokens': ((usage or {}).get('prompt_tokens_details') or {}).get('cached_tokens', native.get('cache_n')),
              'api_output_tokens': api_tokens,
              'api_reasoning_tokens': ((usage or {}).get('completion_tokens_details') or {}).get('reasoning_tokens'),
              'independent_token_method': 'emitted_ids' if exact else 'separate_channel_retokenization',
              'emitted_ids_decode_matches_visible': tokenizer.tok.decode(emitted) == thought + output if exact else None,
              'independent_output_tokens': independent, 'independent_reasoning_tokens': len(thought_ids),
              'independent_final_tokens': len(output_ids), 'independent_joined_tokens': len(joined_ids),
              'tokenizer_roundtrip_ok': thought_roundtrip and content_roundtrip and joined_roundtrip,
              'first_event_visible_tokens': len(first_ids), 'estimated_decode_tokens_after_first': after_first,
              'api_minus_independent_tokens': None if api_tokens is None else api_tokens - independent,
              'external_e2e_tps': divide(independent, wall),
              'external_estimated_decode_tps': divide(after_first, estimated_decode),
              'api_e2e_tps': divide(api_tokens, wall), 'hardware': hardware}
    atomic_json(dest / 'result.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--arm', choices=PROVIDERS, required=True)
    parser.add_argument('--phase', choices=('performance', 'evalplus'), required=True)
    parser.add_argument('--effort', choices=('none', 'high', 'xhigh'), default='none')
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--pilot', type=Path, required=True)
    parser.add_argument('--gguf', type=Path, required=True)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--timeout', type=float, default=3600)
    parser.add_argument('--limit', type=int, help='Stop after this many planned requests for an explicitly limited diagnostic.')
    args = parser.parse_args()
    if args.phase == 'performance' and args.repeats < 3:
        raise ValueError('Performance measurement requires three or more repeats')
    base, model, provider = PROVIDERS[args.arm]
    run_id = args.arm + ('-' + args.effort if args.phase == 'evalplus' else '')
    run = args.root / args.phase / run_id
    run.mkdir(parents=True, exist_ok=True)
    guard = socket.socket()
    if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
        guard.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    guard.bind(('127.0.0.1', 48194))

    tasks = plan_tasks(args.pilot, args.baseline, args.phase, args.effort, args.repeats)
    if args.limit:
        tasks = tasks[:args.limit]
    tokenizer = IndependentTokenizer(provider, args.pilot, args.gguf)
    row = verify_endpoint(base, model)
    identity = {'arm': args.arm, 'phase': args.phase, 'requested_effort': args.effort,
                'model': model, 'endpoint': base, 'plan_sha256': json_digest(tasks),
                'client_sha256': digest(Path(__file__).read_bytes()), 'context': 32768,
                'timeout_seconds': args.timeout, 'tokenizer': tokenizer.metadata,
                'requested_sampling': {'temperature': 1.0, 'top_p': 0.95, 'top_k': 20, 'min_p': 0.0,
                                       'presence_penalty': 0.0, 'repeat_penalty': 1.0, 'seed': 424242},
                'single_concurrency': True, 'automatic_retries': 0, 'planned_requests': len(tasks)}
    identity_path = run / 'identity.json'
    if identity_path.exists():
        if read_json(identity_path) != identity:
            raise RuntimeError('Refusing to mix different benchmark configurations')
    else:
        atomic_json(identity_path, identity)
        atomic_json(run / 'plan.json', tasks)
        atomic_json(run / 'model-catalog-row.json', row)

    stamp = time.time_ns()
    sampler = HardwareSampler(run / f'hardware-{stamp}.jsonl')
    sampler.start()
    batch_start = clock_ns()
    try:
        for index, task in enumerate(tasks, 1):
            dest = run / ('requests' if args.phase == 'evalplus' else f'repeat-{task["repeat"]}') / task['id'].replace('/', '_')
            if (dest / 'result.json').exists():
                continue
            if dest.exists():
                raise RuntimeError(f'Incomplete ambiguous request directory {dest}; inspect before continuing')
            dest.mkdir(parents=True)
            result = collect(base, model, provider, task, dest, args.timeout, tokenizer, sampler)
            speed = result['external_estimated_decode_tps']
            print(f'{run_id} {index}/{len(tasks)} {task["id"]} rep={task["repeat"]} '
                  f'wall={result["wall_s"]:.2f}s visible={result["independent_output_tokens"]} '
                  f'decode={speed:.1f}' if speed is not None else f'{run_id} {index}/{len(tasks)} no measurable decode', flush=True)
            if result['error']:
                raise RuntimeError('A transport or protocol failure was saved; inspect before proceeding')
    finally:
        sampler.finish()
        atomic_json(run / f'batch-{stamp}.json', {'batch_wall_s': seconds(batch_start, clock_ns()),
                                                 'start_utc_ns': stamp})
        guard.close()
    atomic_json(run / 'generation-complete.json', {'planned_requests': len(tasks), 'completed_utc_ns': time.time_ns()})


if __name__ == '__main__':
    main()
