"""Offset-preserving masks for prose scans and edits."""
import re

BIB_HEADING = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\d+(?:\.\d+)*\.?\s+)?(daftar\s+pustaka|referensi|references|bibliography|daftar\s+rujukan)\s*$",
    re.IGNORECASE,
)
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
_INLINE = re.compile(
    r"(?P<ticks>`+).*?(?P=ticks)|(?:https?://|www\.)[^\s<>\"”]+|\b[\w.+-]+@[\w.-]+\.\w+"
    r"|\bInstitut Teknologi Sepuluh Nopember\b"
    r"|(?<!\w)(?:[A-Z]:\\|\.{0,2}/)[^\s<>]+"
    r"|\b[\w-]+\.(?:csv|json|md|txt|pdf|docx?|pptx?|xlsx?|html?|py|js|ts|sql|xml|png|jpe?g|zip)\b"
    r"|\]\([^)]+\)|<[^>\n]+>|\b10\.\d{4,9}/\S+|\$[^$\n]+\$",
    re.I,
)
_QUOTES = re.compile(r'“[^”]*”|‘[^’]*’|"[^"]*"|(?<!\w)\'[^\']*\'(?!\w)')


def mask_protected(text, *, bibliography=True, quotes=True, single_terms=False):
    """Keep line breaks and offsets so replacements can use the original text."""
    lines = []
    fence = None
    in_bib = False
    for line in text.splitlines(keepends=True):
        marker = _FENCE.match(line)
        if fence or marker:
            if not fence:
                fence = marker[1]
            elif marker and marker[1].startswith(fence) and not line[marker.end():].strip():
                fence = None
            lines.append(re.sub(r"[^\r\n]", " ", line))
            continue
        if bibliography and BIB_HEADING.match(line):
            in_bib = True
        if in_bib or line.lstrip().startswith(">"):
            lines.append(re.sub(r"[^\r\n]", " ", line))
        else:
            lines.append(_INLINE.sub(lambda m: "\ufffc" * len(m[0]), line))
    masked = "".join(lines)
    if quotes:
        # Keep delimiters visible for punctuation checks around direct speech.
        def hide_quote(m):
            # Single-quoted vocabulary examples remain reviewable in audits.
            if single_terms and m[0].startswith("'"):
                return m[0]
            return m[0][0] + re.sub(r"[^\r\n]", "\ufffc", m[0][1:-1]) + m[0][-1]

        masked = _QUOTES.sub(hide_quote, masked)
    return masked
