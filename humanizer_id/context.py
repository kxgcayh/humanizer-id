"""Local, conservative checks for known false positives in the Indonesian rules."""
import re


def _definition(left, right):
    return bool(re.match(
        r"\s+(?:adalah|ialah|merupakan)\s+(?:ilmu|kajian|studi|cabang ilmu)\b", right
    ))


def _artifact(left, right):
    return bool(
        re.search(r"\b(?:menemukan|menggali|mengasah|menajamkan|memegang|menancapkan)\s+(?:sebuah\s+)?$", left)
        or re.match(r"\s+(?:(?:itu|ini)\s+)?(?:terbuat|berkarat|menancap|patah|tajam)\b", right)
    )


def _temporal(left, right):
    return bool(re.match(r"\s+lain\b", right))


def _question(left, right):
    return bool(
        (not left.strip() and "?" in right)
        or re.search(r"\b(?:bertanya|menanyakan|tahu|mengetahui|mencari tahu|ingat)\s+$", left)
    )


_EXCEPTIONS = {
    "BAK-006": ("metodologi", _definition),
    "KLK-006": ("ujung tombak", _artifact),
    "JRN18-008": ("sementara orang", _temporal),
    "BSE-002": ("di mana", _question),
    "CX11-001": ("di mana", _question),
}


def first_relevant_match(rule, pattern, line):
    """Skip only the specific occurrence. A later use may still need review."""
    match = pattern.search(line)
    if not match or rule not in _EXCEPTIONS:
        return match
    phrase, exception = _EXCEPTIONS[rule]
    while match:
        offset = match[0].lower().find(phrase)
        if offset < 0:
            break
        start = match.start() + offset
        left = re.split(r"[.!?;\n]", line[:start])[-1].lower()
        right = re.split(r"[.!;]", line[start + len(phrase):], maxsplit=1)[0].lower()
        if not exception(left, right):
            break
        match = pattern.search(line, start + len(phrase))
    return match
