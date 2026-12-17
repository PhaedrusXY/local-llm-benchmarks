"""Scan local completion JSONL and export text-free metrics without running inference."""
import argparse
from bisect import bisect_left
import csv
import hashlib
import json
from pathlib import Path

from detectors import CFG, candidate_exists, earliest, fenced, guarded, measure

CONDITIONS = ("nvfp4-high", "nvfp4-off", "iq3-xxs-high", "iq3-xxs-off",
              "iq3-s-high", "iq3-s-off", "mellum-off", "mellum-thinking")
STRATEGIES = ("A", "C", "D", "E", "F")
FLAGS = ("base_pass", "expanded_pass", "cap", "reasoning_present", "final_present",
         "v_ref", "v_any_period", "reason_p_rep", "final_strong", "p_suspect",
         "final_prose_strong", "code_flag", "reason_long_run", "final_long_run")
CUT_FIELDS = tuple(field for strategy in STRATEGIES[1:] for field in
                   (strategy + "_at_token", strategy + "_prefix_candidate"))
FIELDS = ("condition", "task_id", "generated_tokens", "input_tokens", "decode_ms", *FLAGS, *CUT_FIELDS)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def partition(task):
    digest = hashlib.sha256((CFG["holdout_salt"] + "\n" + task).encode()).digest()
    return "held-out" if int.from_bytes(digest[:4], "big") % 100 < CFG["holdout_percent"] else "development"


def split_source(text, extracted):
    spans = list(fenced(text))
    if not spans:
        return ("", text) if candidate_exists(text) else (text, extracted)
    cursor = 0
    prose = []
    for start, end, _ in spans:
        prose.append(text[cursor:start])
        cursor = end
    return "\n".join([*prose, text[cursor:]]), "\n\n".join(code for _, _, code in spans)


def prefix_scale(meta, reasoning, final, arguments):
    total = meta.get("generated_tokens")
    native = meta.get("native_reasoning_tokens")
    r_est, f_est = meta.get("reasoning_tokens_estimated"), meta.get("final_tokens_estimated")
    if not total:
        return 0., 0.
    if not arguments and reasoning and final and native is not None and 0 <= native <= total:
        return native, total - native
    if not arguments and reasoning and final and r_est is not None and f_est is not None and r_est + f_est:
        reason_budget = total * r_est / (r_est + f_est)
        return reason_budget, total - reason_budget
    visible = len(reasoning) + len(final) + len(arguments)
    return (total * len(reasoning) / visible, total * len(final) / visible) if visible else (0., 0.)


def pick_trigger(reason_at, final_at):
    if reason_at is not None:
        return "reasoning", reason_at
    return "final", final_at


def replay(meta, measures, reason, final, arguments, stream, safe):
    """Grades and generation duration do not decide whether or when to trigger."""
    total = meta.get("generated_tokens")
    reason_budget, final_budget = prefix_scale(meta, reason, final, arguments)
    rm, fm = measures["reasoning"], measures["final_raw"]
    triggers = {
        "C": pick_trigger(rm["v_ref_at"], fm["v_ref_at"]),
        "D": pick_trigger(earliest(rm["v_ref_at"], rm["p_at"]), earliest(fm["v_ref_at"], fm["p_at"])),
        "E": ("reasoning", safe[0]),
        "F": ("reasoning", safe[1]),
    }
    for strategy in STRATEGIES:
        field, position = triggers.get(strategy, (None, None))
        row = dict(strategy=strategy, detect_char=position, delivered_char=None, estimated_token_at=None,
                   estimated_tokens_avoided=0, prefix_candidate=False)
        if position is not None:
            text, budget, prior = ((reason, reason_budget, 0) if field == "reasoning"
                                   else (final, final_budget, reason_budget))
            boundaries = (stream or {}).get(field, [])
            index = bisect_left(boundaries, position)
            delivered = boundaries[index] if index < len(boundaries) else position
            row.update(delivered_char=delivered, prefix_candidate=(candidate_exists(text[:delivered])
                       or (field == "final" and candidate_exists(reason))))
            if total is not None and text:
                cut = min(total, max(1, round(prior + budget * delivered / len(text))))
                row.update(estimated_token_at=cut, estimated_tokens_avoided=max(0, int(total - cut)))
        yield row


def strong(metrics):
    return metrics["v_ref"] or metrics["p"] == "REPETITION"


def scan(record):
    reason = record.get("reasoning", "")
    final = record.get("final", "")
    arguments = record.get("tool_arguments", "")
    prose, code = split_source(final, record.get("extracted_code", ""))
    channels = {"reasoning": measure(reason), "final_raw": measure(final), "final_prose": measure(prose),
                "code": measure(code or record.get("extracted_code", "")), "tool_arguments": measure(arguments)}
    rm, fm = channels["reasoning"], channels["final_raw"]
    safe = guarded(reason, rm)
    flags = {
        "base_pass": record.get("base_pass"), "expanded_pass": record.get("expanded_pass"),
        "cap": (record.get("finish_reason") in ("length", "limit", "max_tokens")
                or (record.get("max_tokens") is not None and record["generated_tokens"] >= record["max_tokens"])),
        "reasoning_present": bool(reason), "final_present": bool(final),
        "v_ref": rm["v_ref"] or fm["v_ref"], "v_any_period": rm["v"] or fm["v"],
        "reason_p_rep": rm["p"] == "REPETITION", "final_strong": strong(fm),
        "p_suspect": rm["p"] == "SUSPECT" or fm["p"] == "SUSPECT",
        "final_prose_strong": strong(channels["final_prose"]), "code_flag": strong(channels["code"]),
        "reason_long_run": rm["p_run_at"] is not None, "final_long_run": fm["p_run_at"] is not None,
    }
    row = {key: record.get(key) for key in FIELDS[:5]}
    row.update({key: int(value) if value is not None else "" for key, value in flags.items()})
    for event in replay(record, channels, reason, final, arguments, record.get("stream_boundaries"), safe):
        strategy = event["strategy"]
        if strategy != "A":
            row[strategy + "_at_token"] = event["estimated_token_at"]
            row[strategy + "_prefix_candidate"] = int(event["prefix_candidate"])
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("local_jsonl", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.local_jsonl.open(encoding="utf-8") as stream:
        rows = [scan(json.loads(line)) for line in stream if line.strip()]
    write_csv(args.out, rows, FIELDS)


if __name__ == "__main__":
    main()
