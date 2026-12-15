"""Locate possible missing, substituted and extra lyrics in an existing transcript."""

import re
import unicodedata
from dataclasses import asdict, dataclass

# Accumulate costs in two rows and keep one traceback byte per cell.
MATCH, SUBSTITUTE, DELETE, INSERT = range(4)
MAX_CELLS = 10_000_000


def words(text: str) -> list[str]:
    """Keep spelling differences visible. Strip Whisper timestamps and join contractions."""
    text = unicodedata.normalize("NFC", text).casefold()
    text = re.sub(r"<\|\d+(?:\.\d+)?\|>", " ", text)
    return re.findall(r"[^\W_]+", text.replace("’", "").replace("'", ""))


def _alignment(expected: list[str], heard: list[str]):
    """Minimum word edit distance. Trace back diagonally first to resolve ties consistently."""
    n, m = len(expected), len(heard)
    if (n + 1) * (m + 1) > MAX_CELLS:
        raise ValueError("Transcript too long for alignment. Split both texts at a verse boundary.")
    moves = [bytearray([INSERT]) * (m + 1)]
    previous = list(range(m + 1))
    for i, word in enumerate(expected, 1):
        row = bytearray(m + 1)
        row[0] = DELETE
        current = [i]
        for j, actual in enumerate(heard, 1):
            if word == actual:
                current.append(previous[j - 1])
                continue
            sub, delete, insert = previous[j - 1], previous[j], current[-1]
            cost = min(sub, delete, insert)
            current.append(cost + 1)
            row[j] = SUBSTITUTE if sub == cost else DELETE if delete == cost else INSERT
        moves.append(row)
        previous = current

    steps = []
    i, j = n, m
    while i or j:
        move = moves[i][j]
        if move != INSERT:
            i -= 1
        if move != DELETE:
            j -= 1
        steps.append((move, i, j))
    return reversed(steps)


@dataclass
class Line:
    line: int
    expected: str
    heard: str = ""
    substitutions: int = 0
    deletions: int = 0
    insertions: int = 0


def audit(reference: str, transcript: str) -> dict:
    """Align once across line breaks so a missing line need not shift every later line."""
    lines = []
    expected = []
    owners = []
    for number, text in enumerate(reference.splitlines(), 1):
        tokens = words(text)
        if tokens:
            owners.extend([len(lines)] * len(tokens))
            lines.append(Line(number, " ".join(tokens)))
            expected.extend(tokens)
    if not expected:
        raise ValueError("The reference needs at least one word")
    heard = words(transcript)
    aligned = [[] for _ in lines]
    for move, i, j in _alignment(expected, heard):
        # Assign boundary insertions to the preceding word, or the first line at the start.
        owner = owners[max(0, i - 1) if move == INSERT else i]
        line = lines[owner]
        if move != DELETE:
            aligned[owner].append(heard[j])
        if move == SUBSTITUTE:
            line.substitutions += 1
        elif move == DELETE:
            line.deletions += 1
        elif move == INSERT:
            line.insertions += 1

    flagged = []
    errors = 0
    for line, tokens in zip(lines, aligned, strict=True):
        edits = line.substitutions + line.deletions + line.insertions
        if edits:
            errors += edits
            line.heard = " ".join(tokens)
            flagged.append(asdict(line))
    return {
        "reference_words": len(expected),
        "transcript_words": len(heard),
        "edits": errors,
        "word_error_rate": errors / len(expected),
        "flagged_lines": flagged,
    }


def format_audit(result: dict) -> str:
    rows = [
        f"{result['edits']} edits across {result['reference_words']} reference words "
        f"({result['word_error_rate']:.1%} word error rate)"
    ]
    for item in result["flagged_lines"]:
        rows.append(f"Line {item['line']}  {item['expected']}")
        rows.append(f"  Heard  {item['heard'] or '[no words aligned]'}")
    return "\n".join(rows)
