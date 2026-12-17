"""Compare observable markers in two drafts. This cannot prove equivalence."""
import re

from .academic import _NARRATIVE_CITE_RE, _PAREN_CITE_RE
from .protection import _QUOTES

_MARKERS = {
    "quantities": re.compile(
        r"(?:(?:[<>≤≥=±]|[<>]=|Rp)\s*)?[+-]?\d+(?:[.,]\d+)*"
        r"(?:[ \t]*(?:%|°[CF]|(?:kg|mg|g|mm|cm|km|m|ml|L|ms|s|Hz|MHz|GB|MB|Mbps|"
        r"detik|menit|jam|hari|bulan|tahun|persen|orang|sampel|juta|miliar)\b))?"
    ),
    "negation": re.compile(r"\b(?:tidak|tak|bukan|belum|tanpa|jangan|kecuali)\b", re.I),
    "modality": re.compile(
        r"\b(?:dapat|mungkin|bisa|cenderung|diperkirakan|diharapkan|berpotensi|"
        r"diduga|kemungkinan|terbukti|membuktikan|pasti|harus|wajib|sebaiknya|akan)\b", re.I
    ),
    "quotes": _QUOTES,
    "links": re.compile(r"https?://[^\s<>]+|\b10\.\d{4,9}/\S+", re.I),
    "citations": re.compile(
        rf"{_NARRATIVE_CITE_RE.pattern}|{_PAREN_CITE_RE.pattern}|\[\d+(?:[,– -]+\d+)*\]"
    ),
}


def compare_texts(original, revision):
    """Compare ordered occurrences, retaining duplicates."""
    changes = []
    for category, pattern in _MARKERS.items():
        before = [m[0] for m in pattern.finditer(original)]
        after = [m[0] for m in pattern.finditer(revision)]
        if before != after:
            changes.append({"category": category, "before": before, "after": after})
    return {"needs_review": bool(changes), "changes": changes}


def format_comparison(result):
    lines = ["[Perbandingan naskah]"]
    for change in result["changes"]:
        lines.append(f"{change['category']}: {change['before']} -> {change['after']}")
    if not result["changes"]:
        lines.append("Penanda yang diperiksa tetap sama. Periksa makna secara manual.")
    return "\n".join(lines)
