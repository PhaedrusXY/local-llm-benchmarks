"""Render comparison figures from the public numerical analysis."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt


PERFORMANCE_LABELS = {'magnitude-dflash': 'Magnitude · DFlash2',
                      'basalt-no-draft': 'Basalt · no draft',
                      'basalt-dflash': 'Basalt · DFlash2'}
COLORS = {'magnitude-dflash': '#697d91', 'basalt-no-draft': '#D4A25A', 'basalt-dflash': '#147D79'}


def performance_chart(summary, output):
    rows = {(row['condition'], row['group']): row for row in summary['performance']}
    conditions = list(PERFORMANCE_LABELS)
    categories = ['coding', 'math', 'structured', 'conversation', 'creative', 'long-context']
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.4, 5.2), gridspec_kw={'width_ratios': [1.55, 1]})
    width = .24
    for index, condition in enumerate(conditions):
        color = COLORS[condition]
        values = [rows[condition, 'category:' + category]['external_estimated_decode_tps'] for category in categories]
        left.barh([i + (index-1)*width for i in range(len(categories))], values, height=width,
                  color=color, label=PERFORMANCE_LABELS[condition])
    left.set_yticks(range(len(categories)), ['Coding', 'Math', 'Structured', 'Conversation', 'Creative', 'Long context'])
    left.invert_yaxis()
    left.set_xlabel('Estimated client decode tokens/s')
    left.grid(axis='x', alpha=.20)
    left.set_axisbelow(True)
    left.legend(loc='lower right', fontsize=9, frameon=False)
    for index, condition in enumerate(conditions):
        pooled = rows[condition, 'original-panel']['external_estimated_decode_tps']
        repeats = [rows[condition, 'original-panel:repeat-' + str(i)]['external_estimated_decode_tps']
                   for i in range(1, 4) if (condition, 'original-panel:repeat-' + str(i)) in rows]
        native = rows[condition, 'original-panel']['native_decode_tps']
        right.barh(index, pooled, height=.53, color=COLORS[condition], alpha=.82)
        right.scatter(repeats, [index]*len(repeats), marker='o', facecolors='white', edgecolors='#242A30', zorder=3, s=34)
        right.scatter([native], [index], marker='D', color='#222222', s=18, zorder=3)
        right.text(max([pooled, native] + repeats) + 7, index, f'{pooled:.1f}', va='center', fontsize=10)
    right.set_yticks(range(len(conditions)), ['Magnitude', 'Basalt no draft', 'Basalt DFlash2'])
    right.invert_yaxis()
    right.axvline(252.8, color='#147D79', linestyle='--', linewidth=1.0, alpha=.65)
    right.set_xlabel('Original seven-task panel tokens/s')
    right.set_xlim(0, max(290, right.get_xlim()[1] + 15))
    right.grid(axis='x', alpha=.20)
    right.set_axisbelow(True)
    fig.suptitle('Externally timed decode throughput on the RTX 4070', fontsize=15, fontweight='bold', x=.48, y=.97)
    fig.text(.5, .035, 'Bars: pooled client estimate · circles: one Magnitude / three Basalt rounds · diamonds: native counters · dashed: original 252.8', fontsize=9, ha='center')
    for axis in (left, right):
        axis.spines[['top', 'right']].set_visible(False)
        axis.tick_params(axis='both', labelsize=9)
    fig.tight_layout(rect=[0, .09, 1, .93])
    fig.savefig(output / 'performance.png', dpi=175, facecolor='white')
    plt.close(fig)


def accuracy_chart(summary, output):
    names = {'nvfp4-off': 'Magnitude NVFP4 · off', 'nvfp4-high': 'Magnitude NVFP4 · high',
             'mellum-off': 'Mellum Instruct', 'mellum-thinking': 'Mellum Thinking',
             'basalt-dflash-none': 'Basalt Qwen4 · off', 'basalt-dflash-high': 'Basalt Qwen4 · high'}
    index = {row['condition']: row for row in summary['accuracy'] if row['suite'] == 'combined'}
    order = [name for name in names if name in index]
    labels = [names[name] for name in order]
    rows = [index[name] for name in order]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.2, 5.6), gridspec_kw={'width_ratios': [1.4, 1]})
    y = list(range(len(rows)))
    colors = ['#147D79' if name.startswith('basalt') else '#697d91' for name in order]
    a.barh([i-.17 for i in y], [row['base_accuracy']*100 for row in rows], height=.32, color='#b1bac3', label='Original tests')
    a.barh([i+.17 for i in y], [row['expanded_accuracy']*100 for row in rows], height=.32, color=colors, label='Expanded tests')
    a.set_yticks(y, labels)
    a.set_xlim(0, 103)
    a.invert_yaxis()
    a.set_xlabel('Pass@1 (%) on 542 tasks')
    a.legend(frameon=False, fontsize=9, loc='lower left', bbox_to_anchor=(0, 1.015), ncol=2)
    b.barh(y, [row['expanded_correct_per_hour'] for row in rows], color=colors, height=.56)
    for i, row in enumerate(rows):
        b.text(row['expanded_correct_per_hour'] + max(r['expanded_correct_per_hour'] for r in rows)*.012, i,
               f'{row["expanded_correct_per_hour"]:.0f}', va='center', fontsize=9)
    b.set_yticks(y, ['']*len(y))
    b.invert_yaxis()
    b.set_xlabel('Expanded correct solutions per request hour')
    b.set_xlim(0, max(row['expanded_correct_per_hour'] for row in rows)*1.15)
    for axis in (a, b):
        axis.spines[['top', 'right']].set_visible(False)
        axis.grid(axis='x', alpha=.20)
        axis.set_axisbelow(True)
    fig.suptitle('Full EvalPlus accuracy and generation efficiency', fontsize=15, fontweight='bold', y=.96)
    fig.text(.5, .025, 'Request hours exclude model startup, grading and supervisor time. All 542 attempts are included.', ha='center', fontsize=9)
    fig.tight_layout(rect=[0, .07, 1, .92])
    fig.savefig(output / 'evalplus.png', dpi=175, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    content = json.loads(args.analysis.read_text(encoding='utf-8'))
    performance_chart(content, args.output)
    if 'accuracy' in content:
        accuracy_chart(content, args.output)
