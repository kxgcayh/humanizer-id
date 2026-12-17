"""Scope-aware UNSIA checks. The 2024 final project guide applies only to unsia-ta."""
import math
import re

from .prose import words
from .protection import mask_protected

IDS = {"unsia", "unsia-ta", "unsia-tugas"}
CITATION_STYLES = ("auto", "ieee", "author-year")
_SECTIONS = re.compile(r"^(abstrak|abstract)\s*[:.]?$", re.I)
_KEYWORDS = re.compile(r"^(kata\s*kunci|key\s*words?)\s*[:：-]\s*(.*)$", re.I)
_END = re.compile(r"^(?:bab\s+[ivx\d]+|pendahuluan|daftar\s+isi|kata\s+pengantar|daftar pustaka|referensi)\b", re.I)
_PERSONAL = re.compile(r"\b(?:saya|aku|kami|kita|kamu|anda|engkau|kalian)\b", re.I)
_FORMAT = {"font", "font_pt", "paper", "margin_cm", "spacing", "abstract_spacing", "indent_cm", "alignment"}


def configure(campus, overrides=None, citation_style=None):
    """Validate a per-document override without mutating packaged defaults."""
    if overrides is None:
        overrides = {}
    if not isinstance(overrides, dict):
        raise ValueError("Requirements must be a JSON object")
    result = dict(campus)
    for key, value in overrides.items():
        if key == "margin_cm":
            if not isinstance(value, dict) or not value or not set(value) <= {"atas", "bawah", "kiri", "kanan"}:
                raise ValueError("Invalid margin_cm keys")
            if any(not _number(n) or n < 0 for n in value.values()):
                raise ValueError("Margins must be non-negative numbers")
            value = {**result.get(key, {}), **value}
        elif key in {"formal", "require_abstracts"}:
            if not isinstance(value, bool):
                raise ValueError(f"{key} must be true or false")
        elif key in {"font_pt", "spacing", "abstract_spacing", "indent_cm"}:
            if not _number(value) or value < 0 or (value == 0 and key != "indent_cm"):
                raise ValueError(f"Invalid value for {key}")
        elif key == "font":
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid font")
        elif key == "paper" and value == "A4":
            pass
        elif key == "alignment" and value in ("both", "left", "right", "center"):
            pass
        elif key == "citation_style" and value in CITATION_STYLES:
            pass
        else:
            raise ValueError(f"Unknown requirement or invalid value: {key}")
        result[key] = value
    if citation_style is not None:
        if citation_style not in CITATION_STYLES:
            raise ValueError(f"Unknown citation style: {citation_style}")
        result["citation_style"] = citation_style
    return result


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def heading(line):
    return line.strip().lstrip("#").strip().strip("*_ ")


def abstract_head(line):
    match = _SECTIONS.fullmatch(heading(line))
    return match[1].lower() if match else None


def abstract_end(line):
    return bool(_KEYWORDS.match(heading(line)) or _END.match(heading(line)) or line.startswith("#"))


def issue(code, message, line=None):
    return {"id": code, "message": message, "baris": line, "action": "review"}


def abstract_checks(text, config, docx=False):
    lines = text.splitlines()
    issues = []
    max_words = config.get("abstract_max_words", 200)
    max_terms = config.get("max_keywords", 5)
    for language, keywords in (("abstrak", "Kata kunci"), ("abstract", "Keywords")):
        start = next((n for n, line in enumerate(lines) if abstract_head(line) == language), None)
        if start is None:
            issues.append(issue("UNSIA-ABSTRACT", f"Bagian {language} belum ditemukan."))
            continue
        content, terms = [], []
        for line in lines[start + 1:]:
            label = _KEYWORDS.match(heading(line).replace("**", ""))
            if label:
                if label[1].lower().startswith(keywords[:3].lower()):
                    terms = [t.strip() for t in re.split("[,;]", label[2]) if t.strip()]
                break
            if abstract_head(line) or abstract_end(line):
                break
            content.append(line.strip())
        body = "\n".join(content).strip()
        count = len(words(body))
        if not count or count > max_words:
            issues.append(issue("UNSIA-WORDS", f"{language.title()} berisi {count} kata. Batasnya {max_words} kata.", start + 1))
        if re.search(r"\n\n" if not docx else r"\n", body):
            issues.append(issue("UNSIA-PARAGRAPH", f"Satukan {language} dalam satu paragraf.", start + 1))
        if re.search(r"\[\d+[^]]*\]|\b(?:gambar|tabel|figure|table)\s+\d|\([^()]*\b(?:19|20)\d{2}[a-z]?\)", body, re.I):
            issues.append(issue("UNSIA-REFERENCE", f"Periksa rujukan pustaka, tabel, atau gambar dalam {language}.", start + 1))
        if not terms or len(terms) > max_terms:
            issues.append(issue("UNSIA-KEYWORDS", f"{keywords} harus memuat 1–{max_terms} kata atau frasa.", start + 1))
        if sorted(terms, key=str.casefold) != terms:
            issues.append(issue("UNSIA-ORDER", f"Urutkan {keywords} menurut abjad.", start + 1))
    return issues


def campus_review(text, config, docx_path=None):
    issues = []
    manual = list(config["aturan_khusus"])
    if config["formal"]:
        for number, line in enumerate(mask_protected(text).splitlines(), 1):
            match = _PERSONAL.search(line)
            if match:
                issues.append(issue("UNSIA-PERSON", f"Tinjau kata ganti ‘{match[0]}’ dalam ragam ilmiah.", number))
    if config.get("require_abstracts"):
        issues.extend(abstract_checks(text, config, bool(docx_path)))
    else:
        manual = [note for note in manual if "abstrak" not in note]
    formatting = "not_requested"
    checked = []
    if _FORMAT.intersection(config):
        if docx_path:
            from .word_layout import check_layout
            warnings, missing, checked = check_layout(docx_path, config)
            issues.extend(warnings)
            manual.extend(missing)
            formatting = "partial" if missing else "checked"
        else:
            formatting = "unavailable"
            manual.append("Periksa tata letak pada berkas DOCX asli atau PDF akhir.")
    return {"id": config["id"], "name": config["nama"], "guide": config["pedoman"],
            "formatting": formatting, "issues": issues, "manual_checks": manual,
            "checked_properties": checked}


def format_campus(result):
    lines = [f"[{result['name']}]", result["guide"]]
    for item in result["issues"]:
        location = f"L{item['baris']} " if item["baris"] else ""
        lines.append(f"{location}[{item['id']}] {item['message']}")
    lines.extend(f"[Manual] {note}" for note in result["manual_checks"])
    return "\n".join(lines)
