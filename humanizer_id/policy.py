"""Only reviewed spelling pairs and explicit reductions can be applied."""
import re

# IDs are deliberately bounded. New rules always start as suggestions.
_SPELLING = {
    *(f"IDK-{i:03}" for i in (1, 2, 3)),
    *(f"IDE-{i:03}" for i in range(1, 15)),
    *(f"BAK-{i:03}" for i in (1, 2, 3, 4, 5, 7, 8, 9, 10)),
    *(f"EYD-{i:03}" for i in range(34, 58)),
    *(f"EYD-{i:03}" for i in (
        78, 80, 83, 84, 85, 86, 87, 88, 90, 92, 93, 94, 95, 98, 99, 100,
        101, 105, 106, 107, 108, 111, 113, 115, 116, 120, 121, 122, 123,
        124, 125, 129, 133, 139, 141, 147, 149, 151, 153, 154, 159, 162,
        165, 172, 173, 174, 175, 189, 192, 193, 203, 228, 251, 270, 305,
    )),
    "BSE-003", "BSE-004",
}
# Reviewed subsets of rules with several alternatives.
_PAIRS = {
    "BPBI-001": {"karir": "karier"},
    "BPBI-004": {"azas": "asas", "apotik": "apotek"},
    "TMS-042": {"sekedar": "sekadar"},
    "BPK-015": {"kwalitas": "kualitas", "kwantitas": "kuantitas", "kwitansi": "kuitansi",
                "jadual": "jadwal"},
    "BPK-016": {"prosen": "persen", "prosentase": "persentase", "kuisioner": "kuesioner"},
    "BPK-017": {"sistim": "sistem", "metoda": "metode", "methode": "metode",
                "hipotesa": "hipotesis", "diagnosa": "diagnosis"},
    "BPK-018": {"obyek": "objek", "subyek": "subjek"},
    "BPK-027": {"produktifitas": "produktivitas", "kreatifitas": "kreativitas",
                "sensitifitas": "sensitivitas", "kompetitifitas": "kompetitivitas"},
    "BPK-028": {"pebruari": "Februari", "nopember": "November"},
    "BPK-029": {"jum'at": "Jumat", "rabo": "Rabu", "rebo": "Rabu"},
    "BPK-030": {"tehnik": "teknik", "technik": "teknik"},
    "BPK-031": {"photo copi": "fotokopi", "foto copy": "fotokopi"},
    "TMS-036": {"akte": "akta", "beaya": "biaya", "efektip": "efektif",
                "effektif": "efektif", "effisien": "efisien"},
    "TIQ-003": {"aktifitas": "aktivitas"},
    "BPBI-002": {"antri": "antre", "atlit": "atlet", "faksimil": "faksimile",
                 "filem": "film", "ijin": "izin", "khabar": "kabar", "kongkrit": "konkret",
                 "tentram": "tenteram", "jiarah": "ziarah"},
    "TBBBI-001": {"membahas tentang": "membahas"},
    "TBBBI-004": {"menjelaskan mengenai": "menjelaskan"},
    "JSK-007": {"pengetauan": "pengetahuan", "cendrung": "cenderung",
                "defenisi": "definisi", "kesangupan": "kesanggupan"},
    "JSK-008": {"dikelas": "di kelas", "kejenjang": "ke jenjang", "disana": "di sana",
                "disini": "di sini", "disitu": "di situ"},
    "TMS-052": {"keikut sertaan": "keikutsertaan", "cendikia": "cendekia",
                "cendikiawan": "cendekiawan", "memperngaruhi": "memengaruhi"},
    "RGM-002": {"ketawa": "tertawa"},
}


def replacements(entry):
    pattern = entry["pola"].strip()
    options = entry["saran_pengganti"]
    if entry["id"] in _SPELLING and isinstance(options, list) and len(options) == 1:
        if all(re.fullmatch(r"[a-zA-Z -]{2,40}", value) for value in (pattern, options[0])):
            return {pattern.lower(): options[0]}
    pairs = _PAIRS.get(entry["id"])
    if not pairs:
        return {}
    if entry["id"] == "TIQ-003":
        return pairs if "aktifitas → aktivitas" in options else {}
    sources = {s.strip().lower() for s in pattern.split("/")}
    result = {a: b for a, b in pairs.items() if a in sources and b in options}
    if "jum'at" in result:
        result["jum’at"] = result["jum'at"]
    return result


def action(entry, matched):
    if matched.lower() in replacements(entry):
        return "autofix"
    return "review" if entry["pola"].startswith("[telaah]") or entry["id"] in {
        "BAK-006", "UIN-010", "UNJA-005"
    } else "suggest"
