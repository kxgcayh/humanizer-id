"""Small Indonesian prose segmenter shared by scoring and editorial checks."""
from dataclasses import dataclass
import re

from .protection import mask_protected

_LIST = re.compile(r"^(?:[-+*]|\d+[.)])\s+")
_TITLE = re.compile(r"\b(?:dr|drs|dra|prof|ir|sdr|sdri|ny|tn|no|hlm|hal|jl|kec|kab|pt|mis|s\.d)\.$", re.I)
_INITIAL = re.compile(r"(?:^|\s)[A-Z]\.$")
_CITATION = re.compile(r"\b(?:dkk|et al|dst|dsb|dll|yaitu|M\.Si|S\.Pd|S\.Kom|M\.Kom)\.$", re.I)
_BOUNDARY = re.compile(r"""[.!?]+["”’')]*\s+""")
_WORD = re.compile(r"\b\w+(?:[-.,]\w+)*\b")


@dataclass(frozen=True)
class Paragraph:
    line: int
    text: str
    section: int


def paragraphs(text):
    """Yield prose with source line numbers, joining soft-wrapped lines."""
    lines = []
    start = section = 0
    for number, raw in enumerate(mask_protected(text, quotes=False).splitlines(), 1):
        value = raw.strip()
        heading = value.startswith(("#", "|"))
        item = _LIST.match(value)
        if not value or heading or item:
            if lines:
                yield Paragraph(start, " ".join(lines), section)
                lines.clear()
            if heading or item:
                section += 1
            if not value or heading:
                continue
            value = value[item.end():]
        if not lines:
            start = number
        lines.append(value)
    if lines:
        yield Paragraph(start, " ".join(lines), section)


def sentences(paragraph):
    start = 0
    for boundary in _BOUNDARY.finditer(paragraph):
        end = boundary.end()
        if boundary[0].strip() == ".":
            tail = paragraph[max(start, boundary.start() - 18):boundary.start() + 1]
            following = paragraph[end:end + 1]
            if _TITLE.search(tail) or (_INITIAL.search(tail) and following.isupper()):
                continue
            if _CITATION.search(tail) and (following == "(" or following.islower() or following.isdigit()):
                continue
        yield paragraph[start:end].strip()
        start = end
    if paragraph[start:].strip():
        yield paragraph[start:].strip()


def words(sentence):
    return _WORD.findall(sentence)
