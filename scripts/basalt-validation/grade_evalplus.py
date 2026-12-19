"""Extract frozen final answers and grade them in the pinned official Linux evaluator."""

import argparse
import ast
import hashlib
import json
import time
from pathlib import Path

from evalplus.sanitize import sanitize
from pinned_evaluator import get_official, suite_data


PROMPTS_SHA256 = '3c49abf79de86eb829efd386678df7cacf1bcab721431c9a3f63ca4da4b11aa2'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jsonl(path, rows):
    path.write_bytes(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows).encode('utf-8'))


def archived_final_parser(file):
    # Reuse precisely the text-only function from the frozen earlier generator.
    if not file.exists():
        def final_only(msg):
            final = msg.get('content')
            if not isinstance(final, str):
                return '', 'missing_final'
            if '</think>' in final:
                final = final.rsplit('</think>', 1)[1]
            if '<think>' in final or '<analysis>' in final:
                return '', 'unfinished_reasoning'
            return final, 'ok' if final.strip() else 'missing_final'
        return final_only
    tree = ast.parse(file.read_bytes())
    tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'final_only']
    scope = {}
    exec(compile(tree, 'archived final extractor', 'exec'), scope)
    return scope['final_only']


def extract(run, prompt, final_parser):
    folder = run / 'requests' / prompt['task_id'].replace('/', '_')
    result = read(folder / 'result.json')
    if result['task_id'] != prompt['task_id']:
        raise ValueError('Frozen request identifier mismatch')
    raw_path = folder / 'raw.json'
    raw = read(raw_path)
    candidate = folder / 'candidate.py'
    extraction = folder / 'extraction.json'
    if extraction.exists():
        receipt = read(extraction)
        if receipt['raw_response_sha256'] != sha(raw_path) or receipt['candidate_sha256'] != sha(candidate):
            raise ValueError('Previously extracted candidate hash mismatch')
        return candidate.read_text(encoding='utf-8'), receipt
    final, status = final_parser(raw['choices'][0]['message'])
    if result.get('error'):
        final, status = '', 'transport_failure'
    try:
        solution = sanitize(final, entrypoint=prompt['entry_point']) if final else ''
        status = status if status != 'ok' else ('ok' if solution.strip() else 'empty_extraction')
    except Exception as error:
        # Keep the original response and distinguish failed extraction from a model test failure.
        solution, status = '', 'sanitizer_error'
        (folder / 'sanitizer-error.txt').write_text(type(error).__name__, encoding='utf-8')
    candidate.write_text(solution, encoding='utf-8')
    (folder / 'extracted-final.txt').write_text(final, encoding='utf-8')
    receipt = {'task_id': prompt['task_id'], 'parse_status': status, 'raw_response_sha256': sha(raw_path),
               'candidate_sha256': sha(candidate), 'final_chars': len(final), 'candidate_chars': len(solution)}
    write(extraction, receipt)
    return solution, receipt


def finish_suite(official, protocol, historical, suite, prompts, run, destination, final_parser, controls):
    data = suite_data(historical, suite, protocol['datasets'][suite])
    ids = protocol['datasets'][suite]['task_ids']
    if controls:
        ids = ids[:1]
        task = data[ids[0]]
        samples = [{'task_id': ids[0], 'solution': task['prompt'] + task['canonical_solution']},
                   {'task_id': ids[0], 'solution': 'def ' + task['entry_point'] + '(*args, **kwargs):\n    raise AssertionError()\n'}]
    else:
        samples = [{'task_id': tid, 'solution': extract(run, prompts[tid], final_parser)[0]} for tid in ids]
    complete = destination / 'complete.json'
    if complete.exists():
        prior = read(complete)
        path = destination / prior['receipt_directory'] / 'artifacts' / 'results.json'
        if sha(path) != prior['results_sha256']:
            raise ValueError('Prior official grade hash mismatch')
        return read(path)['eval']
    destination.mkdir(parents=True, exist_ok=True)
    work = destination / ('attempt-' + str(time.time_ns()))
    work.mkdir()
    dataset, sample_path = work / 'dataset.jsonl', work / 'samples.jsonl'
    jsonl(dataset, [data[task_id] for task_id in ids])
    jsonl(sample_path, samples)
    artifacts = work / 'artifacts'
    official.evaluate(suite, dataset, sample_path, work, artifacts, ids, controls)
    result_path = artifacts / 'results.json'
    invocation = read(artifacts / 'invocation.json')
    if invocation['samples_sha256'] != sha(sample_path) or invocation['dataset_sha256'] != sha(dataset):
        raise ValueError('Official invocation hash mismatch')
    write(complete, {'receipt_directory': work.name, 'results_sha256': sha(result_path),
                     'sample_sha256': sha(sample_path), 'dataset_sha256': sha(dataset), 'task_count': len(ids)})
    return read(result_path)['eval']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--historical', type=Path, required=True)
    parser.add_argument('--repository', type=Path, help='Checkout containing the existing pinned scripts/grade.py')
    parser.add_argument('--effort', choices=('none', 'high'), nargs='+', default=['none', 'high'])
    args = parser.parse_args()
    repository = args.repository or args.historical / 'github-public'
    official, protocol, environment = get_official(args.historical.resolve(), repository.resolve(), time.time() + 7200)
    grading = args.root / 'grading'
    grading.mkdir(exist_ok=True)
    write(grading / ('environment-' + str(time.time_ns()) + '.json'), environment)
    prompts_path = args.historical / 'prompts.json'
    if sha(prompts_path) != PROMPTS_SHA256:
        raise ValueError('Frozen prompt file changed')
    prompts = {row['task_id']: row for row in read(prompts_path)}
    final_parser = archived_final_parser(args.historical / 'generate.py')

    for suite in ('humaneval', 'mbpp'):
        finish_suite(official, protocol, args.historical, suite, prompts, None,
                     grading / 'controls' / suite, final_parser, True)
        print(f'Official {suite} canonical/failure controls passed.', flush=True)

    for effort in args.effort:
        arm = 'basalt-dflash-' + effort
        run = args.root / 'evalplus' / arm
        if not (run / 'generation-complete.json').exists():
            raise ValueError(f'Generation incomplete for {arm}')
        outcomes = []
        for suite in ('humaneval', 'mbpp'):
            results = finish_suite(official, protocol, args.historical, suite, prompts, run,
                                   grading / arm / suite, final_parser, False)
            for task_id in protocol['datasets'][suite]['task_ids']:
                result = results[task_id][0]
                receipt = read(run / 'requests' / task_id.replace('/', '_') / 'extraction.json')
                outcomes.append({'condition': arm, 'task_id': task_id, 'suite': suite,
                                 'base_status': result['base_status'], 'plus_status': result['plus_status'],
                                 'base_pass': result['base_status'] == 'pass',
                                 'expanded_pass': result['base_status'] == 'pass' and result['plus_status'] == 'pass',
                                 'parse_status': receipt['parse_status'], 'candidate_sha256': receipt['candidate_sha256'],
                                 'final_chars': receipt['final_chars'], 'candidate_chars': receipt['candidate_chars']})
            print(f'{arm} {suite} official grade complete ({len(results)} tasks).', flush=True)
        if len(outcomes) != 542:
            raise ValueError('Official grade count does not match frozen full benchmark')
        write(grading / arm / 'outcomes.json', outcomes)
        print(arm, 'base', sum(row['base_pass'] for row in outcomes), 'expanded', sum(row['expanded_pass'] for row in outcomes), flush=True)


if __name__ == '__main__':
    main()
