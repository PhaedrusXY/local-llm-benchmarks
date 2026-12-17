"""Independent offline instruments. Positions count Unicode characters, with exclusive endpoints."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from bisect import bisect_left, bisect_right
import ast
import json
import re

CFG = json.loads(Path(__file__).with_name("detector_config.json").read_text(encoding="utf8"))
MIN_PERIOD = CFG["v_min_period"]
COPIES = CFG["v_copies"]
ANCHOR = CFG["anchor_width"]
SPLIT = re.compile(r"[.!?\n;:]+")
WORD = re.compile(r"\S+")
FENCE = re.compile(r"(?m)^[ \t]*([\x60~]{3,})[^\n]*(?:\n|$)")
CODE_LINE = re.compile(r"(?m)^[ \t]*(?:def |class |import |from \S+ import |return |(?:if|for|while) .{1,100}:|[\w.]+\s*=(?!=))")


@dataclass(frozen=True)
class ExactRun:
    start: int
    period: int
    fire: int
    end: int

    @property
    def copies(self):
        return (self.end - self.start) // self.period


def exact_extent(text, start, period):
    fire = start + period * COPIES
    end = fire
    block = text[start:start + period]
    while text.startswith(block, end):
        end += period
    while end < len(text) and text[end] == text[end - period]:
        end += 1
    return ExactRun(start, period, fire, end)


def verbatim_reference(text):
    """The published scanner breaks on the first mismatch, so the gate is period 120."""
    consecutive = 0
    needed = (COPIES - 1) * MIN_PERIOD
    for index, (a, b) in enumerate(zip(text, text[MIN_PERIOD:])):
        consecutive = consecutive + 1 if a == b else 0
        if consecutive == needed:
            return exact_extent(text, index - needed + 1, MIN_PERIOD)
    return None


def verbatim_general(text, reference=None):
    """Spec variant. Every legal first block intersects an aligned sample of ANCHOR chars."""
    if len(text) < MIN_PERIOD * COPIES:
        return None
    best = reference
    limit = best.fire if best else len(text) + 1
    keys = {text[i:i + ANCHOR] for i in range(0, limit - 4 * MIN_PERIOD - ANCHOR + 1, ANCHOR)}
    locs = defaultdict(list)
    for i in range(limit - ANCHOR + 1):
        key = text[i:i + ANCHOR]
        if key in keys:
            locs[key].append(i)
    for left in range(0, len(text) - 4 * MIN_PERIOD - ANCHOR + 1, ANCHOR):
        if left + 4 * MIN_PERIOD + ANCHOR > limit:
            break
        key = text[left:left + ANCHOR]
        positions = locs[key]
        lower = bisect_left(positions, left + MIN_PERIOD)
        upper = bisect_right(positions, left + (limit - left - ANCHOR) // 4)
        for index in range(lower, upper):
            period = positions[index] - left
            start = left
            left_limit = max(0, left - ANCHOR + 1)
            if start + COPIES * period >= limit + ANCHOR - 1:
                break
            if any(not text.startswith(key, left + k * period) for k in range(2, COPIES)):
                continue
            while start > left_limit and text[start - 1] == text[start + period - 1]:
                start -= 1
            fire = start + COPIES * period
            if fire < limit and fire <= len(text) and text[start:fire - period] == text[start + period:fire]:
                best = exact_extent(text, start, period)
                limit = fire
    return best


def clause_spans(text):
    start = 0
    for m in SPLIT.finditer(text):
        yield start, m.start(), m.start() + 1
        start = m.end()
    yield start, len(text), len(text)


def pairs_available(edges, available):
    """Reference uses 'a or b unscored', with traversal ordered by a then b."""
    seen = set()
    pairs = 0
    for a, b in edges:
        if b < available and (a not in seen or b not in seen):
            pairs += 1
            seen.update((a, b))
    return pairs


def paraphrase(text):
    clauses, ends = [], []
    max_words = 0
    word_hit = None
    for start, end, ready in clause_spans(text):
        raw = text[start:end].strip()
        if len(raw) >= CFG["p_clause_chars"] and len(clauses) < CFG["p_max_clauses"]:
            clauses.append(" ".join(raw.lower().split()))
            ends.append(ready)
        words = list(WORD.finditer(text, start, end))
        max_words = max(max_words, len(words))
        threshold = CFG["p_unpunctuated_repetition"]
        if len(words) >= threshold and word_hit is None:
            word_hit = min(len(text), words[threshold - 1].end() + 1)

    char_counts = [Counter(c) for c in clauses]
    edges = []
    ceiling = CFG["p_similarity"]
    for a, left in enumerate(clauses):
        for b in range(a + CFG["p_min_gap"], min(len(clauses), a + CFG["p_exclusive_window"])):
            right = clauses[b]
            denominator = len(left) + len(right)
            if (abs(len(left) - len(right)) > .6 * max(len(left), len(right))
                    or 2 * min(len(left), len(right)) / denominator < ceiling):
                continue
            if left != right:
                small, large = sorted((char_counts[a], char_counts[b]), key=len)
                overlap = sum(min(n, large.get(ch, 0)) for ch, n in small.items())
                if 2 * overlap / denominator < ceiling or SequenceMatcher(None, left, right).ratio() < ceiling:
                    continue
            edges.append((a, b))

    pair_count = pairs_available(edges, len(clauses))
    pair_hit = next((ends[b] for b in sorted({b for _, b in edges})
                     if pairs_available(edges, b + 1) >= CFG["p_pairs_repetition"]), None)
    tokens = text.lower().split()
    n = CFG["p_shingle_words"]
    first, last, counts = {}, {}, Counter()
    for i in range(len(tokens) - n + 1):
        key = tuple(tokens[i:i + n])
        first.setdefault(key, i)
        last[key] = i
        counts[key] += 1
    shingles = sum(v >= CFG["p_shingle_occurrences"] and last[k] - first[k] >= CFG["p_shingle_gap"]
                   for k, v in counts.items())
    if pair_count >= CFG["p_pairs_repetition"] or max_words >= CFG["p_unpunctuated_repetition"]:
        verdict = "REPETITION"
    elif (pair_count >= CFG["p_pairs_suspect"] or max_words >= CFG["p_unpunctuated_suspect"]
          or shingles >= CFG["p_shingle_types_suspect"]):
        verdict = "SUSPECT"
    else:
        verdict = "OK"
    return dict(p=verdict, p_pairs=pair_count, p_run_words=max_words, p_shingles=shingles,
                p_pair_at=pair_hit, p_run_at=word_hit, p_at=earliest(pair_hit, word_hit), clauses=len(clauses))


def earliest(*values):
    return min((v for v in values if v is not None), default=None)


def fenced(text):
    """Opening markers are observable without a closing marker. Return source spans."""
    current = None
    for match in FENCE.finditer(text):
        if current is None:
            current = match
        elif match[1][0] == current[1][0] and len(match[1]) >= len(current[1]):
            yield current.start(), match.end(), text[current.end():match.start()]
            current = None
    if current is not None:
        yield current.start(), len(text), text[current.end():]


def word_diversity(words, order=1):
    words = list(words)
    if len(words) < order:
        return None
    if order == 1:
        return len(set(words)) / len(words)
    return len(set(zip(words, words[1:]))) / (len(words) - 1)


def top_repeat(items):
    return max(Counter(x for x in items if x).values(), default=0)


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def measure(text):
    ref = verbatim_reference(text)
    general = verbatim_general(text, ref)
    p = paraphrase(text)
    clean_lines = [" ".join(x.lower().split()) for x in text.splitlines()]
    arith = [x for x in clean_lines if re.search(r"\d\s*[-+=*/]\s*-?\d", x)]
    words = re.findall(r"\b[\w'-]+\b", text.lower())
    window = CFG["safe_window_words"]
    diversity = [word_diversity(words[i:i + window], 2) for i in range(0, len(words) - window + 1, window // 2)]
    return {**p, "has_text": bool(text.strip()), "chars": len(text), "words": len(words),
            "v_ref": bool(ref), "v_ref_at": ref.fire if ref else None,
            "v": bool(general), "v_at": general.fire if general else None,
            "v_start": general.start if general else None, "v_period": general.period if general else None,
            "v_copies": general.copies if general else None,
            "v_coverage": (general.end - general.start) / len(text) if general else None,
            "repeat_line": top_repeat(x for x in clean_lines if len(x) >= 24),
            "repeat_paragraph": top_repeat(norm(x) for x in re.split(r"\n\s*\n", text) if len(norm(x)) >= 36),
            "repeat_arithmetic": top_repeat(arith),
            "repeat_plan": top_repeat(x for x in clean_lines if len(x) >= 30 and
                                      re.match(r"^(?:we (?:need|should)|i (?:need|should)|let(?:'s| us)|so we|now we)\b", x)),
            "repeat_code_block": top_repeat(norm(block) for _, _, block in fenced(text)),
            "unique_word_ratio": word_diversity(words),
            "head_bigram_ratio": word_diversity(words[:window], 2) if len(words) >= window else None,
            "tail_bigram_ratio": word_diversity(words[-window:], 2) if len(words) >= window else None,
            "min_window_bigram_ratio": min(diversity, default=None)}


def candidate_exists(text):
    """Parseable function with substantive body. This is only a prefix artifact proxy."""
    chunks = [code for _, _, code in fenced(text)]
    chunks.append(text.strip())
    for chunk in chunks:
        try:
            tree = ast.parse(chunk)
        except (SyntaxError, ValueError, RecursionError):
            continue
        for fn in (n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))):
            if any(isinstance(n, (ast.Return, ast.Yield)) for n in ast.walk(fn)):
                return True
    return False


def low_diversity_noncode(text):
    tail = re.findall(r"\b[\w'-]+\b", text[-2700:].lower())[-CFG["safe_window_words"]:]
    tail_lines = text[-2700:].splitlines()
    return (len(tail) >= CFG["safe_min_words"]
            and word_diversity(tail, 2) <= CFG["safe_max_bigram_diversity"]
            and len(CODE_LINE.findall(text[-2700:])) * 2 < max(2, len(tail_lines))
            and not candidate_exists(text))


def guarded(reasoning, overall):
    """E fires on reasoning only. F requires independent evidence after E."""
    if not (overall["v"] or overall["p_at"]):
        return None, None, ""
    spans = [(a, b) for a, b, _ in fenced(reasoning)]
    cursor = 0
    prose = []
    for a, b in [*spans, (len(reasoning), len(reasoning))]:
        if a > cursor:
            prose.append((cursor, reasoning[cursor:a]))
        cursor = b
    for offset, chunk in prose:
        v = verbatim_general(chunk, verbatim_reference(chunk)) if spans else None
        v_at = v.fire if spans and v else overall["v_at"] if not spans else None
        p = paraphrase(chunk) if spans else overall
        possible = [(at, kind) for at,kind in ((v_at,"verbatim"),(p["p_at"],"P with low diversity"))
                    if at is not None and
                    (kind == "verbatim" or low_diversity_noncode(chunk[:at])) and
                    not candidate_exists(reasoning[:offset + at])]
        if not possible:
            continue
        first, kind = min(possible)
        # Confirmation uses entirely fresh text, with no evidence crossing the warning.
        following = chunk[first:]
        f_v = verbatim_general(following, verbatim_reference(following))
        f_p = paraphrase(following)["p_at"]
        if f_p and not low_diversity_noncode(following[:f_p]):
            f_p = None
        second = earliest(f_v.fire if f_v else None, f_p)
        if second is not None and candidate_exists(reasoning[:offset + first + second]):
            second = None
        return offset + first, offset + first + second if second is not None else None, kind
    return None, None, ""
