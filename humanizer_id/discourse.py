"""Review cues for paragraph transitions, repeated openings and duplication."""
from itertools import groupby
import re
from statistics import pstdev

from .prose import paragraphs, sentences, words
from .protection import mask_protected

_TRANSITION = re.compile(
    r"^(selain itu|lebih lanjut|oleh karena itu|di sisi lain|dengan demikian|"
    r"sementara itu|selanjutnya|namun|kemudian|akibatnya|konsekuensinya|"
    r"meskipun demikian|sebaliknya|di samping itu)\b", re.I,
)
_REFERENCE = re.compile(r"^(hal (?:ini|itu|tersebut)|berdasarkan uraian tersebut)\b", re.I)


def _cue(rule, paragraph, phrase, lines, advice):
    return {
        "id": rule, "kategori": "wacana", "action": "review",
        "baris": paragraph.line, "related_lines": lines, "pola": phrase,
        "kalimat": paragraph.text.replace("\ufffc", "")[:240],
        "saran": [advice], "penjelasan": f"{advice} (baris {', '.join(map(str, lines))})",
    }


def _opening(value):
    transition = _TRANSITION.match(value)
    if transition:
        return transition[0].lower()
    tokens = words(value.lower())
    return " ".join(tokens[:3]) if len(tokens) >= 5 else ""


def check_discourse(text):
    """Return review suggestions only. Group runs so long repetitions get one cue."""
    findings = []
    blocks = list(paragraphs(mask_protected(text)))
    for (_, phrase), group in groupby(blocks, key=lambda p: (p.section, _opening(p.text))):
        run = list(group)
        if phrase and len(run) >= 3:
            findings.append(_cue("WAC-001", run[0], phrase, [p.line for p in run],
                                 "Periksa apakah setiap paragraf memerlukan pembuka yang sama."))
    previous = None
    for p in blocks:
        if previous is None or previous.section != p.section:
            reference = _REFERENCE.match(p.text)
            if reference:
                findings.append(_cue("WAC-002", p, reference[0], [p.line],
                                     "Sebutkan acuan frasa ini jika belum jelas pada awal bagian."))
        parts = list(sentences(p.text))
        for phrase, group in groupby(parts, key=_opening):
            run = list(group)
            if phrase and len(run) >= 3 and len(set(run)) > 1:
                findings.append(_cue("WAC-003", p, phrase, [p.line],
                                     f"Tinjau pembuka yang sama pada {len(run)} kalimat berurutan."))
        for sentence, group in groupby(parts):
            if len(words(sentence)) >= 5 and len(list(group)) > 1:
                findings.append(_cue("WAC-004", p, sentence[:90], [p.line],
                                     "Periksa apakah pengulangan kalimat ini disengaja."))
        if previous and previous.section == p.section and p.text == previous.text and len(words(p.text)) >= 5:
            findings.append(_cue("WAC-005", p, p.text[:90], [previous.line, p.line],
                                 "Periksa apakah paragraf ini tersalin dua kali."))
        previous = p
    return sorted(findings, key=lambda item: item["baris"])


def rhythm(text):
    """Descriptive statistics only. Never prescribe a target distribution."""
    blocks = list(paragraphs(text))
    lengths = [n for p in blocks for s in sentences(p.text) if (n := len(words(s)))]
    return {
        "paragraphs": len(blocks),
        "sentence_words_min": min(lengths, default=0),
        "sentence_words_max": max(lengths, default=0),
        "sentence_words_sd": round(pstdev(lengths), 2) if len(lengths) > 1 else None,
    }
