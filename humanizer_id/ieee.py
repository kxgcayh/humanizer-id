"""IEEE-style numeric citation matching on already masked prose."""
from collections import Counter
import re

# Accept both [1], [2]–[4] and [1, 2-4]. Limit expansion of malformed ranges.
_GROUP = re.compile(r"\[(\d[\d,\s–—-]*)\](?:\s*[-–—]\s*\[(\d+)\])?")
_PART = re.compile(r"(\d{1,5})(?:\s*[-–—]\s*(\d{1,5}))?")
_ENTRY = re.compile(r"^[ \t]*(?:[-*][ \t]+)?\[(\d{1,5})\]", re.M)


def has_numeric(body, bibliography):
    return bool(_ENTRY.search(bibliography) or _GROUP.search(body))


def _expand(match):
    inside = match[1] + ("-" + match[2] if match[2] else "")
    numbers = []
    for part in inside.split(","):
        pair = _PART.fullmatch(part.strip())
        if not pair:
            return []
        low = int(pair[1])
        high = int(pair[2] or low)
        if not 0 < low <= high or high - low > 1000:
            return []
        numbers.extend(range(low, high + 1))
    return numbers


def numeric_citations(body, bibliography, *, author_year=False):
    """Check distinct references and numbering by order of first appearance."""
    problems = []
    cited = {}
    for match in _GROUP.finditer(body):
        numbers = _expand(match)
        if not numbers:
            problems.append(f"Nomor atau rentang sitasi tidak valid: {match[0][:60]}")
        for number in numbers:
            cited.setdefault(number, None)

    starts = list(_ENTRY.finditer(bibliography))
    entries = []
    for index, entry in enumerate(starts):
        number = int(entry[1])
        end = starts[index + 1].start() if index + 1 < len(starts) else len(bibliography)
        if not bibliography[entry.end():end].strip():
            problems.append(f"Entri [{number}] tidak berisi rujukan.")
        entries.append(number)
    counts = Counter(entries)
    if author_year:
        problems.append("Sitasi nama-tahun terdeteksi. Periksa penggunaan nomor IEEE.")
    if not cited:
        problems.append("Tidak ditemukan sitasi numerik dalam teks.")
    if not entries:
        problems.append("Tidak ditemukan entri bernomor dalam daftar pustaka.")
    if list(cited) != list(range(1, len(cited) + 1)):
        problems.append("Urutan kemunculan pertama sitasi harus dimulai dari [1] dan berurutan.")
    if entries != list(range(1, len(entries) + 1)):
        problems.append("Nomor daftar pustaka harus berurutan mulai dari [1].")
    duplicates = [f"[{n}]" for n, count in counts.items() if count > 1]
    if duplicates:
        problems.append("Nomor ganda dalam daftar pustaka: " + ", ".join(duplicates))
    return {
        "style": "ieee",
        "has_bibliography": bool(bibliography.strip()),
        "in_text_count": len(cited),
        "bibliography_count": len(entries),
        "missing_in_bibliography": [f"[{n}]" for n in cited if n not in counts],
        "uncited_in_bibliography": [f"[{n}]" for n in counts if n not in cited],
        "mixed_etal_dkk": False,
        "duplicate_numbers": duplicates,
        "issues": problems,
    }
