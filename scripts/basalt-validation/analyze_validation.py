"""Offline analysis of the validation's text-free CSV receipts and historical EvalPlus results."""

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    if rows:
        with path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


def groups(rows, *fields):
    result = defaultdict(list)
    for row in rows:
        result[tuple(row[field] for field in fields)].append(row)
    return result


def number(row, field):
    item = row.get(field)
    return float(item) if item not in ('', None) else None


def measured(rows, field):
    return [float(row[field]) for row in rows if row.get(field) not in ('', None)]


def total(rows, field):
    return sum(measured(rows, field))


def rate(numerator, denominator):
    return numerator / denominator if denominator and numerator is not None else None


def percentile(values, probability):
    if not values:
        return None
    ordered = sorted(values)
    index = probability * (len(ordered) - 1)
    lower = math.floor(index)
    return ordered[lower] + (index - lower) * (ordered[math.ceil(index)] - ordered[lower])


def max_or_none(values):
    return max(values) if values else None


def spec_rate(rows):
    proposed = total(rows, 'proposed_tokens')
    return rate(total(rows, 'accepted_tokens'), proposed)


def time_weighted(rows, field):
    observed = [row for row in rows if number(row, field) is not None]
    return rate(sum(number(row, field) * number(row, 'wall_s') for row in observed), total(observed, 'wall_s'))


def timing(rows):
    good = [row for row in rows if row['request_status'] == 'completed']
    stream = [row for row in good if (number(row, 'estimated_decode_s') or 0) > 0]
    native = [row for row in good if (number(row, 'native_decode_ms') or 0) > 0 and number(row, 'native_decode_tokens') is not None]
    prompt = [row for row in good if (number(row, 'native_prompt_ms') or 0) > 0 and number(row, 'native_prompt_tokens') is not None]
    duration = total(rows, 'wall_s')
    gap_rows = [row for row in good if number(row, 'api_minus_independent_tokens') is not None]
    power = [row for row in rows if number(row, 'gpu_w_mean') is not None]
    energy = sum(number(row, 'gpu_w_mean') * number(row, 'wall_s') / 3600 for row in power)
    ttfts = measured(good, 'ttft_s')
    wall = measured(rows, 'wall_s')
    return {'attempts': len(rows), 'completed': len(good), 'wall_s': duration,
            'prompt_tokens_api': int(total(good, 'prompt_tokens_api')),
            'api_output_tokens': int(total(good, 'api_output_tokens')),
            'independent_output_tokens': int(total(good, 'independent_output_tokens')),
            'independent_reasoning_tokens': int(total(good, 'independent_reasoning_tokens')),
            'independent_final_tokens': int(total(good, 'independent_final_tokens')),
            'api_reasoning_tokens': int(total(good, 'api_reasoning_tokens')),
            'api_reasoning_counts_available': len(measured(good, 'api_reasoning_tokens')),
            'token_count_gap_sum': int(total(gap_rows, 'api_minus_independent_tokens')),
            'token_count_gap_median': median(measured(gap_rows, 'api_minus_independent_tokens')) if gap_rows else None,
            'token_count_gap_max_abs': max_or_none([abs(x) for x in measured(gap_rows, 'api_minus_independent_tokens')]),
            'external_e2e_tps': rate(total(good, 'independent_output_tokens'), duration),
            'external_estimated_decode_tps': rate(total(stream, 'estimated_decode_tokens_after_first'), total(stream, 'estimated_decode_s')),
            'native_decode_tps': rate(1000 * total(native, 'native_decode_tokens'), total(native, 'native_decode_ms')),
            'native_prefill_tps': rate(1000 * total(prompt, 'native_prompt_tokens'), total(prompt, 'native_prompt_ms')),
            'api_e2e_tps': rate(total(good, 'api_output_tokens'), duration),
            'median_ttft_s': percentile(ttfts, 0.5), 'p90_ttft_s': percentile(ttfts, 0.9),
            'median_task_s': percentile(wall, 0.5), 'p90_task_s': percentile(wall, 0.9), 'p95_task_s': percentile(wall, 0.95),
            'proposed': int(total(good, 'proposed_tokens')), 'accepted': int(total(good, 'accepted_tokens')),
            'rejected': int(total(good, 'rejected_tokens')), 'draft_acceptance': spec_rate(good),
            'cached_prompt_tokens': int(total(good, 'cached_prompt_tokens')),
            'cache_counts_available': len(measured(good, 'cached_prompt_tokens')),
            'max_cached_prompt_tokens': max_or_none(measured(good, 'cached_prompt_tokens')),
            'length_finishes': sum(row['finish_reason'] == 'length' for row in rows),
            'transport_failures': sum(row['request_status'] != 'completed' for row in rows),
            'tokenizer_roundtrip_failures': sum(row['tokenizer_roundtrip_ok'] != 'True' for row in rows),
            'emitted_id_requests': sum(row['token_method'] == 'emitted_ids' for row in rows),
            'peak_system_ram_gib': max_or_none(measured(rows, 'ram_gib_peak')),
            'peak_gpu_mib': max_or_none(measured(rows, 'gpu_mib_peak')),
            'weighted_gpu_util_pct': time_weighted(rows, 'gpu_pct_mean'),
            'weighted_cpu_pct': time_weighted(rows, 'cpu_pct_mean'),
            'gpu_wh_estimate': energy if power else None,
            'weighted_gpu_w': rate(energy * 3600, total(power, 'wall_s')) if power else None,
            'power_measurement_requests': len(power),
            'nearest_sample_requests': sum(row['hardware_sample_scope'] == 'nearest_sample' for row in rows)}


def performance_summary(rows):
    result = []
    for (arm,), all_rows in sorted(groups(rows, 'condition').items()):
        selected = [row for row in all_rows if row.get('primary_comparison', 'True') == 'True']
        extra = [row for row in all_rows if row.get('primary_comparison') == 'False']
        if extra:
            result.append({'condition': arm, 'group': 'additional-delivered-at-stop', **timing(extra)})
        if not selected:
            continue
        result.append({'condition': arm, 'group': 'all', **timing(selected)})
        for (test_set,), subset in sorted(groups(selected, 'set').items()):
            result.append({'condition': arm, 'group': test_set, **timing(subset)})
        for (category,), subset in sorted(groups(selected, 'category').items()):
            result.append({'condition': arm, 'group': 'category:' + category, **timing(subset)})
        panel = [row for row in selected if row['set'] == 'original-panel']
        for (repeat,), subset in sorted(groups(panel, 'repeat').items()):
            result.append({'condition': arm, 'group': 'original-panel:repeat-' + repeat, **timing(subset)})
        after_first = [row for row in panel if row['repeat'] == '1' and row['task_id'] != 'HumanEval/0']
        if after_first:
            result.append({'condition': arm, 'group': 'original-panel:repeat-1-after-first-task', **timing(after_first)})
    return result


def archived_summary(rows):
    result = []
    for (arm, test_set), subset in sorted(groups(rows, 'arm', 'set').items()):
        visible = total(subset, 'independent_tokens')
        after_first = visible - total(subset, 'first_event_tokens')
        result.append({'arm': arm, 'set': test_set, 'requests': len(subset),
                       'api_tokens': int(total(subset, 'api_tokens')), 'independent_tokens': int(visible),
                       'api_minus_independent_tokens': int(total(subset, 'token_gap')),
                       'wall_s': total(subset, 'wall_s'),
                       'external_e2e_tps': rate(visible, total(subset, 'wall_s')),
                       'completion_minus_ttft_decode_proxy_tps': rate(after_first, total(subset, 'completion_minus_ttft_s')),
                       'native_decode_tps': rate(1000 * total(subset, 'native_predicted_tokens'), total(subset, 'native_decode_ms'))})
    return result


def passed(row, field='expanded_pass'):
    return row[field] in ('True', True)


def wilson(k, n):
    if not n:
        return None
    z = 1.959963984540054
    p = k / n
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return [max(0, center-half), min(1, center+half)]


def full_summary(rows, historical=False):
    base = sum(passed(row, 'base_pass') for row in rows)
    expanded = sum(passed(row) for row in rows)
    n = len(rows)
    output_field = 'generated_tokens' if historical else 'api_output_tokens'
    wall_field = 'wall_seconds' if historical else 'wall_s'
    duration, output = total(rows, wall_field), int(total(rows, output_field))
    result = {'n': n, 'base_pass': base, 'expanded_pass': expanded,
              'base_accuracy': rate(base, n), 'expanded_accuracy': rate(expanded, n),
              'base_wilson_95': wilson(base, n), 'expanded_wilson_95': wilson(expanded, n),
              'wall_s': duration, 'api_output_tokens': output, 'api_e2e_tps': rate(output, duration),
              'base_correct_per_hour': rate(base * 3600, duration),
              'expanded_correct_per_hour': rate(expanded * 3600, duration),
              'api_tokens_per_base_correct': rate(output, base),
              'api_tokens_per_expanded_correct': rate(output, expanded),
              'median_task_s': percentile(measured(rows, wall_field), .5),
              'p90_task_s': percentile(measured(rows, wall_field), .9),
              'p95_task_s': percentile(measured(rows, wall_field), .95),
              'length_finishes': sum(row['finish_reason'] == 'length' for row in rows),
              'length_expanded_failures': sum(row['finish_reason'] == 'length' and not passed(row) for row in rows),
              'at_or_above_output_cap': sum((number(row, output_field) or 0) >= (number(row, 'generated_allowance' if historical else 'max_tokens') or math.inf) for row in rows),
              'evaluator_timeout_labels': sum('timeout' in (row['base_status'].lower(), row['plus_status'].lower()) for row in rows)}
    if historical:
        decode = [row for row in rows if (number(row, 'decode_ms') or 0) > 0]
        result.update(native_decode_tps=rate(1000 * total(decode, 'generated_tokens'), total(decode, 'decode_ms')),
                      reported_reasoning_tokens=int(total(rows, 'reasoning_tokens_reported')),
                      reported_reasoning_coverage=len(measured(rows, 'reasoning_tokens_reported')),
                      estimated_reasoning_tokens=int(total(rows, 'reasoning_tokens_estimated')),
                      estimated_final_tokens=int(total(rows, 'final_answer_tokens_estimated')),
                      estimated_reasoning_coverage=len(measured(rows, 'reasoning_tokens_estimated')),
                      estimated_final_coverage=len(measured(rows, 'final_answer_tokens_estimated')),
                      reasoning_channel_requests=sum(row.get('reasoning_channel_emitted') == 'True' for row in rows),
                      empty_final=sum(row.get('empty_final') == 'True' for row in rows),
                      empty_extraction=sum(row.get('empty_extraction') == 'True' for row in rows))
    else:
        measurements = timing(rows)
        result.update({key: measurements[key] for key in ('native_decode_tps', 'external_e2e_tps',
                      'external_estimated_decode_tps', 'independent_output_tokens', 'independent_reasoning_tokens',
                      'independent_final_tokens', 'api_reasoning_tokens', 'api_reasoning_counts_available',
                      'token_count_gap_sum', 'token_count_gap_median', 'token_count_gap_max_abs',
                      'transport_failures', 'peak_system_ram_gib', 'peak_gpu_mib', 'weighted_gpu_w', 'gpu_wh_estimate',
                      'weighted_gpu_util_pct', 'weighted_cpu_pct')})
        result.update(request_timeout_failures=sum(row['request_status'] == 'timeout' for row in rows),
                      empty_final=sum(number(row, 'final_chars') == 0 for row in rows),
                      empty_extraction=sum(number(row, 'candidate_chars') == 0 for row in rows),
                      failure_categories={key[0]: len(group) for key, group in groups(rows, 'failure_category').items()})
    return result


def exact_mcnemar(b, c):
    n = b + c
    if not n:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n)


def merge_historical_reasoning(rows, source):
    if not source.exists():
        return rows
    index = {(row['condition'], row['task_id']): row for row in read_csv(source)}
    for row in rows:
        estimate = index.get((row['condition'], row['task_id']))
        if estimate is None:
            continue
        if number(row, 'generated_tokens') != number(estimate, 'generated_tokens'):
            raise ValueError('Historical reasoning estimate does not match recorded generation count')
        for key in ('reasoning_tokens_reported', 'reasoning_tokens_estimated', 'final_answer_tokens_estimated'):
            if estimate.get(key):
                if row.get(key) and number(row, key) != number(estimate, key):
                    raise ValueError('Historical reasoning estimates disagree')
                row[key] = estimate[key]
    return rows


def paired(left, right, label, suite, field):
    l = {row['task_id']: passed(row, field) for row in left}
    r = {row['task_id']: passed(row, field) for row in right}
    if l.keys() != r.keys():
        raise ValueError(f'Paired task identities differ for {label} {suite}')
    both = sum(l[k] and r[k] for k in l)
    only_left = sum(l[k] and not r[k] for k in l)
    only_right = sum(not l[k] and r[k] for k in l)
    neither = len(l) - both - only_left - only_right
    return {'basalt_condition': left[0]['condition'], 'comparison_condition': label, 'suite': suite,
            'test': field, 'n': len(l), 'both_pass': both, 'basalt_only': only_left,
            'comparison_only': only_right, 'neither_pass': neither,
            'basalt_minus_comparison_pp': 100*(only_left-only_right)/len(l),
            'either_correct': both + only_left + only_right,
            'mcnemar_exact_two_sided_p': exact_mcnemar(only_left, only_right)}


def accuracy_summary(full, historical):
    summaries, disagreements, details = [], [], []
    for source, rows in (('basalt', full), ('historical', historical)):
        for (condition,), group in sorted(groups(rows, 'condition').items()):
            for suite in ('combined', 'humaneval', 'mbpp'):
                subset = group if suite == 'combined' else [row for row in group if row['suite'] == suite]
                summaries.append({'condition': condition, 'suite': suite, 'source': source,
                                  **full_summary(subset, historical=source == 'historical')})
    for (condition,), group in sorted(groups(full, 'condition').items()):
        comparators = {k[0]: v for k, v in groups(historical + full, 'condition').items() if k[0] != condition}
        for label, comparator in sorted(comparators.items()):
            other_tasks = {row['task_id']: row for row in comparator}
            for row in group:
                other = other_tasks[row['task_id']]
                left_base, right_base = passed(row, 'base_pass'), passed(other, 'base_pass')
                left_plus, right_plus = passed(row), passed(other)
                if left_base == right_base and left_plus == right_plus:
                    continue
                details.append({'basalt_condition': condition, 'comparison_condition': label,
                                'suite': row['suite'], 'task_id': row['task_id'],
                                'basalt_base_pass': left_base, 'comparison_base_pass': right_base,
                                'basalt_expanded_pass': left_plus, 'comparison_expanded_pass': right_plus})
            for suite in ('combined', 'humaneval', 'mbpp'):
                left = group if suite == 'combined' else [row for row in group if row['suite'] == suite]
                right = comparator if suite == 'combined' else [row for row in comparator if row['suite'] == suite]
                for field in ('base_pass', 'expanded_pass'):
                    disagreements.append(paired(left, right, label, suite, field))
    return summaries, disagreements, details


def routing_replay(full):
    off = {row['task_id']: row for row in full if row['condition'] == 'basalt-dflash-none'}
    high = {row['task_id']: row for row in full if row['condition'] == 'basalt-dflash-high'}
    if not off or off.keys() != high.keys():
        return []
    original_correct = sum(passed(row) for row in off.values())
    original_wall = total(off.values(), 'wall_s')
    original_tokens = total(off.values(), 'api_output_tokens')
    result = []
    for trigger, field in (('original_test_failure', 'base_pass'), ('expanded_test_failure', 'expanded_pass')):
        routed = [task_id for task_id, row in off.items() if not passed(row, field)]
        fallback = [high[task_id] for task_id in routed]
        recovered = sum(passed(row) for row in fallback)
        total_correct = original_correct + recovered
        wall = original_wall + total(fallback, 'wall_s')
        tokens = int(original_tokens + total(fallback, 'api_output_tokens'))
        result.append({'trigger': trigger, 'initial_attempts': len(off), 'high_attempts': len(routed),
                       'additional_expanded_passes': recovered, 'combined_expanded_passes': total_correct,
                       'combined_expanded_accuracy': rate(total_correct, len(off)), 'request_seconds': wall,
                       'generated_tokens': tokens, 'correct_per_request_hour': rate(total_correct * 3600, wall)})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--historical', type=Path, help='The published eight-way task-results.csv')
    args = parser.parse_args()
    perf = performance_summary(read_csv(args.data / 'performance-tasks.csv'))
    summary = {'performance': perf}
    if (args.data / 'archived-retokenization.csv').exists():
        summary['archived_retokenization'] = archived_summary(read_csv(args.data / 'archived-retokenization.csv'))
    if (args.data / 'evalplus-tasks.csv').exists():
        if not args.historical:
            raise ValueError('A published comparison CSV is required for paired analysis')
        full, historical = read_csv(args.data / 'evalplus-tasks.csv'), read_csv(args.historical)
        merge_historical_reasoning(historical, args.historical.with_name('reasoning-token-breakdown.csv'))
        accuracy, comparisons, details = accuracy_summary(full, historical)
        summary.update(accuracy=accuracy, paired=comparisons, routing_replay=routing_replay(full))
        write_csv(args.data / 'paired-outcomes.csv', comparisons)
        write_csv(args.data / 'paired-disagreements.csv', details)
    (args.data / 'analysis.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8', newline='\n')
    print('Analyzed', len(perf), 'performance summaries and', len(summary.get('paired', [])), 'paired comparisons.')


if __name__ == '__main__':
    main()
