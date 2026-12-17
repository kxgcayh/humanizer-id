"""Read explicit OOXML section, paragraph and run properties without modifying a DOCX."""
from collections import defaultdict
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from .readers import _W_NS as W
from .unsia import abstract_head, abstract_end, heading, issue

_CM = 1440 / 2.54  # Word stores margins and indents in twentieths of a point.
_SKIP = re.compile(r"^(?:bab\s+[\divx]+|(?:gambar|tabel)\s+\d|[\d.]+\s|kata\s*kunci|key\s*words?\b)", re.I)


def _attr(parent, name, attr="val"):
    child = parent.find(W + name) if parent is not None else None
    return child.get(W + attr) if child is not None else None


def _number(raw, scale):
    try:
        return round(int(raw) / scale, 3)
    except (ValueError, TypeError):
        return None


def _styles(root):
    table = {s.get(W + "styleId"): s for s in root.findall(W + "style")}
    normal = next((name for name, s in table.items() if s.get(W + "type") == "paragraph"
                   and s.get(W + "default") in {"1", "true"}), "Normal")

    def chain(name):
        seen = set()
        while name in table and name not in seen:
            seen.add(name)
            yield table[name]
            name = _attr(table[name], "basedOn")

    return normal, chain


def _resolve(nodes, name, attr="val"):
    for node in nodes:
        value = _attr(node, name, attr)
        if value is not None:
            return value
    return None


def check_layout(path, config):
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        styles = (ET.fromstring(archive.read("word/styles.xml"))
                  if "word/styles.xml" in archive.namelist() else ET.Element("styles"))
    normal, chain = _styles(styles)
    defaults = styles.find(W + "docDefaults")
    pdefault = defaults.find(f"{W}pPrDefault/{W}pPr") if defaults is not None else None
    rdefault = defaults.find(f"{W}rPrDefault/{W}rPr") if defaults is not None else None
    checked, missing = set(), set()
    mismatches = defaultdict(list)

    def compare(prop, actual, expected, location):
        if expected is None:
            return
        if actual is None:
            missing.add(prop)
            return
        checked.add(prop)
        if isinstance(expected, str):
            good = actual.casefold() == expected.casefold()
        else:
            good = abs(actual - expected) <= 0.05
        if not good:
            mismatches[(prop, str(actual), str(expected))].append(location)

    sections = list(root.iter(W + "sectPr"))
    for index, section in enumerate(sections or [None], 1):
        place = f"bagian {index}"
        if config.get("paper") == "A4":
            compare("lebar (cm)", _number(_attr(section, "pgSz", "w"), _CM), 21, place)
            compare("tinggi (cm)", _number(_attr(section, "pgSz", "h"), _CM), 29.7, place)
        for side, field in (("atas", "top"), ("bawah", "bottom"), ("kiri", "left"), ("kanan", "right")):
            expected = config.get("margin_cm", {}).get(side)
            compare(f"margin {side} (cm)", _number(_attr(section, "pgMar", field), _CM), expected, place)

    in_abstract = False
    body_paragraphs = 0
    abstract_paragraphs = 0
    body = root.find(W + "body")
    for index, paragraph in enumerate(body.findall(W + "p") if body is not None else [], 1):
        text = "".join(t.text or "" for t in paragraph.iter(W + "t")).strip()
        if not text:
            continue
        if abstract_head(text):
            in_abstract = True
            continue
        if abstract_end(text):
            in_abstract = False
        if heading(text).casefold() in {"daftar pustaka", "referensi", "references", "bibliography"}:
            break
        pp = paragraph.find(W + "pPr")
        style = _attr(pp, "pStyle") or normal
        if (_SKIP.match(text) or text.isupper() or re.search("heading|title|caption|toc|judul|list", style, re.I)
                or (pp is not None and pp.find(W + "numPr") is not None)):
            continue
        if in_abstract:
            abstract_paragraphs += 1
        else:
            body_paragraphs += 1
        location = f"paragraf {index}"
        ancestors = list(chain(style))
        pnodes = [pp, *(s.find(W + "pPr") for s in ancestors), pdefault]
        spacing = "abstract_spacing" if in_abstract else "spacing"
        line = _resolve(pnodes, "spacing", "line")
        rule = _resolve(pnodes, "spacing", "lineRule")
        actual = _number(line, 240) if rule in {None, "auto"} else None
        compare(spacing, actual, config.get(spacing), location)
        compare("alignment", _resolve(pnodes, "jc"), config.get("alignment"), location)
        if not in_abstract:
            compare("indentasi (cm)", _number(_resolve(pnodes, "ind", "firstLine"), _CM),
                    config.get("indent_cm"), location)
        for run in paragraph.iter(W + "r"):
            if not any((t.text or "").strip() for t in run.iter(W + "t")):
                continue
            rp = run.find(W + "rPr")
            rn = [rp, *(s.find(W + "rPr") for s in chain(_attr(rp, "rStyle"))),
                  *(s.find(W + "rPr") for s in ancestors), rdefault]
            font = next((_attr(node, "rFonts", "ascii") or _attr(node, "rFonts", "hAnsi")
                         for node in rn if node is not None and node.find(W + "rFonts") is not None), None)
            compare("font", font, config.get("font"), location)
            compare("ukuran (pt)", _number(_resolve(rn, "sz"), 2), config.get("font_pt"), location)
    if "abstract_spacing" in config and not abstract_paragraphs:
        missing.add("spasi abstrak")
    if not body_paragraphs and any(k in config for k in ("spacing", "alignment", "font", "font_pt", "indent_cm")):
        missing.add("paragraf isi")
    issues = []
    for (prop, actual, expected), places in mismatches.items():
        sample = ", ".join(dict.fromkeys(places[:4]))
        issues.append(issue("UNSIA-LAYOUT", f"{prop} — ditemukan {actual}, pedoman {expected} ({sample})."))
    manual = ["Periksa properti yang tidak dapat dibaca: " + ", ".join(sorted(missing))] if missing else []
    return issues, manual, sorted(checked)
