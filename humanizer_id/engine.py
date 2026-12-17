#!/usr/bin/env python3
"""
Humanizer ID - Skrip Pemindai Kalke, Verba Ringan, & Istilah Lintas Bidang
Lisensi: MIT | Penulis: Hafizh Muzani (apissaj)
Repositori: https://github.com/kxgcayh/humanizer-id

Penggunaan:
    python scripts/audit.py <path_ke_file.md>
    python scripts/audit.py --demo
"""

import sys
import os
import json
import re
import functools
from .academic import (
    check_citations,
    check_italic_foreign,
    check_punctuation_conjunctions,
    compute_readiness_score,
    format_citation_report,
    format_italic_report,
    format_punctuation_report,
    format_score_report,
)
from .matchers import match_custom_rules, _find_custom_rule
from .options import parse_options, PROFILES
from .integrity import compare_texts, format_comparison
from . import unsia
from .context import first_relevant_match
from .discourse import check_discourse, rhythm
from .protection import mask_protected
from .policy import action, replacements
from .readers import read_document
from .report import URUT_PRIORITAS, klasifikasi_prioritas, tulis_laporan

# Pengecualian kaidah per preset domain (audit terfokus)
# 'umum' = tanpa pengecualian (backward-compatible, seluruh kaidah aktif)
PRESET_EXCLUSIONS = {
    "umum": set(),
    "akademik": {
        # Konvensi naskah dinas tidak relevan untuk naskah akademik/jurnal
        "DIN-001", "DIN-003", "SUR-003",
    },
    "dinas": {
        # Kaidah monograf/kurikulum tidak relevan untuk surat dinas
        "BRN-002", "BRN-003", "BRN-004", "BSK-001", "BSK-002", "DIL-008",
    },
    "jurnalistik": {
        # Kaidah monograf & naskah dinas tidak relevan untuk artikel berita/opini
        "BRN-002", "BRN-003", "DIN-001", "DIN-003", "BSK-001", "BSK-002",
        "MBI-002", "MBI-003",
    },
}

PRESET_LABELS = {
    "umum": "Audit Umum (seluruh kaidah)",
    "akademik": "Preset Akademik (skripsi/tesis/jurnal)",
    "dinas": "Preset Dinas (surat/nota/pengumuman instansi)",
    "jurnalistik": "Preset Jurnalistik (berita/opini/rilis pers)",
}


def _resolve_data_dir():
    """Direktori dataset: paket (terpasang via pip) didahulukan, lalu root repo."""
    pkg_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    if os.path.isdir(pkg_dir):
        return pkg_dir
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def load_data(kampus_id=None):
    base_dir = _resolve_data_dir()
    kalke_path = os.path.join(base_dir, "kalke-indonesia.json")
    glosarium_path = os.path.join(base_dir, "glosarium-lintas-bidang.json")
    kampus_path = os.path.join(base_dir, "pedoman-kampus.json")
    
    kalke_dict = {}
    glosarium_dict = {}
    kampus_dict = {}
    
    if os.path.exists(kalke_path):
        with open(kalke_path, "r", encoding="utf-8") as f:
            kalke_dict = json.load(f)
    else:
        raise FileNotFoundError(
            f"Dataset kaidah tidak ditemukan di {kalke_path}. "
            "Audit dibatalkan agar tidak menghasilkan laporan 'bersih' palsu."
        )

    if os.path.exists(glosarium_path):
        with open(glosarium_path, "r", encoding="utf-8") as f:
            glosarium_dict = json.load(f)

    if kampus_id:
        with open(kampus_path, "r", encoding="utf-8") as f:
            kampus_dict = json.load(f).get("kampus", {}).get(kampus_id.lower())
            if kampus_dict:
                print(f"[*] Preset kampus aktif: {kampus_dict.get('nama')} ({kampus_id})", file=sys.stderr)
            else:
                raise ValueError(f"Preset kampus '{kampus_id}' tidak ditemukan di pedoman-kampus.json")

    return kalke_dict, glosarium_dict, kampus_dict

@functools.lru_cache(maxsize=4096)
def _compile_word_pattern(pattern_str, case_sensitive=False):
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(r'\b' + re.escape(pattern_str.strip()) + r'\b', flags)


def audit_text(text, kalke_dict, glosarium_dict, kampus_dict=None, preset="umum", *, discourse=False):
    findings = []
    lines = text.splitlines()
    editable = mask_protected(text).splitlines()
    scan_lines = mask_protected(text, single_terms=True).splitlines() if "'" in text else editable

    # Pre-resolve exclusions and compiled regex scanners once per audit call
    excluded_ids = PRESET_EXCLUSIONS.get(str(preset).lower(), set())
    if (kampus_dict or {}).get("id") in unsia.IDS:
        # The campus review handles personal pronouns using the assignment's register.
        excluded_ids = excluded_ids | {"MKI-001"}
    is_ipb_kampus = bool(kampus_dict and "ipb" in str(kampus_dict.get("nama", "")).lower())

    rule_scanners = []
    for cat_key, cat_data in kalke_dict.get("kategori", {}).items():
        for entry in cat_data.get("entri", []):
            if entry.get("id") in excluded_ids:
                continue
            pattern_str = entry["pola"]
            if pattern_str.startswith("[telaah]"):
                continue
            compiled_list = _find_custom_rule(pattern_str)
            word_rgx = None if compiled_list is not None else _compile_word_pattern(pattern_str)
            rule_scanners.append((cat_key, entry, compiled_list, word_rgx))

    glos_scanners = []
    ekonomi_scanners = []
    for domain_key, domain_data in glosarium_dict.get("bidang", {}).items():
        glos_kat = f"glosarium_{domain_key}"
        glos_id = f"GLOS-{domain_key[:3].upper()}"
        for item in domain_data.get("istilah", []):
            term_raw = item["asing"].split("(")[0].strip()
            if len(term_raw) >= 3:
                is_upper = term_raw.isupper() and len(term_raw) <= 5
                glos_scanners.append((glos_kat, glos_id, item, _compile_word_pattern(term_raw, case_sensitive=is_upper)))
        for item in domain_data.get("kaidah_ekonomi_kata", []):
            jenuh_str = item["jenuh"]
            ekonomi_scanners.append((jenuh_str.lower(), jenuh_str, item))

    glos_scanners.sort(key=lambda entry: -len(entry[2]["asing"].split("(")[0].strip()))
    for line_idx, line in enumerate(scan_lines, start=1):
        clean_line = line.strip()
        if not clean_line or clean_line.startswith("```"):
            continue

        # Pemeriksaan Aturan Khusus Heading / Preset Kampus (bisa jalan pada baris markdown heading #)
        if is_ipb_kampus and clean_line.startswith("#"):
            m_subbab = re.search(r'^(?:#+\s*)(\d+\.\d+\.)\s+(.+)', clean_line)
            if m_subbab:
                findings.append({
                    "baris": line_idx,
                    "kategori": "pedoman_kampus_ipb",
                    "id": "KAMPUS-IPB-01",
                    "pola": m_subbab.group(1),
                    "saran": [m_subbab.group(1)[:-1]],
                    "penjelasan": "Pedoman PPKI IPB Edisi Ke-4: Penomoran sub-bab tidak boleh diakhiri titik (gunakan '" + m_subbab.group(1)[:-1] + "').",
                    "kalimat": lines[line_idx - 1].strip()
                })

        # Baris heading markdown murni dilewati untuk audit leksikal teks isi
        if clean_line.startswith("#"):
            continue

        # 1. Scan Kalke, Verba Ringan, Pola AI, Kata Baku
        for cat_key, entry, compiled_list, word_rgx in rule_scanners:
            matched = False
            span = None
            if compiled_list is not None:
                for rgx in compiled_list:
                    m = first_relevant_match(entry["id"], rgx, clean_line)
                    if m:
                        matched = True
                        span = m.span()
                        break
            else:
                m = first_relevant_match(entry["id"], word_rgx, clean_line)
                if m:
                    matched = True
                    span = m.span()
            if matched:
                decision = action(entry, m[0])
                if editable[line_idx - 1].strip()[slice(*span)] != m[0]:
                    decision = "review"
                suggestions = entry["saran_pengganti"]
                if entry["id"] == "VRB-010" and re.match(r"\s+(kepada|bagi)\b", clean_line[m.end():], re.I):
                    decision = "review"
                    suggestions = ["Jika memakai ‘membantu’, letakkan penerima langsung setelah verba."]
                findings.append({
                    "baris": line_idx,
                    "kategori": cat_key,
                    "id": entry["id"],
                    "pola": entry["pola"],
                    "saran": suggestions,
                    "penjelasan": entry["penjelasan"],
                    "kalimat": lines[line_idx - 1].strip(),
                    "action": decision,
                    "span": span
                })

        # 2. Scan Glosarium Lintas Bidang (Istilah Asing Belum Dibakukan & Ungkapan Jenuh)
        term_spans = []
        for glos_kat, glos_id, item, regex in glos_scanners:
            for term in regex.finditer(clean_line):
                if any(a < term.end() and term.start() < b for a, b in term_spans):
                    continue
                term_spans.append(term.span())
                findings.append({
                    "baris": line_idx,
                    "kategori": glos_kat,
                    "id": glos_id,
                    "span": term.span(),
                    **({"pasti_id": item["pasti_id"]} if "pasti_id" in item else {}),
                    "pola": item["asing"],
                    "saran": [item["baku"]],
                    "penjelasan": item.get("catatan", "Padanan istilah resmi bahasa Indonesia."),
                    "kalimat": lines[line_idx - 1].strip()
                })
                break

        if ekonomi_scanners:
            clean_lower = clean_line.lower()
            for jenuh_lower, jenuh_str, item in ekonomi_scanners:
                if jenuh_lower in clean_lower:
                    findings.append({
                        "baris": line_idx,
                        "kategori": "jurnalistik_ekonomi_kata",
                        "id": "JURNAL-EKONOMI",
                        "pola": jenuh_str,
                        "saran": [item["lugas"]],
                        "penjelasan": item["alasan"],
                        "kalimat": lines[line_idx - 1].strip()
                    })

    if discourse:
        findings.extend(check_discourse(text))
    for item in findings:
        item.setdefault("action", "suggest")
    return findings

def deduplicate_report_findings(findings):
    """Konsolidasikan temuan yang tumpang tindih pada baris yang sama.
    
    Jika beberapa kaidah berbeda memicu span kata/frasa yang beririsan (misal
    UNJA-005, KOH-001, dan TBG-003 pada kata 'Sedangkan'), satukan menjadi
    satu entri laporan dengan rujukan gabungan agar laporan bersih dan informatif.
    """
    if not findings:
        return []
    
    from collections import defaultdict
    by_line = defaultdict(list)
    for f in findings:
        by_line[f["baris"]].append(f)
        
    consolidated = []
    for line_num in sorted(by_line.keys()):
        items = by_line[line_num]
        merged = []
        for it in items:
            it_span = it.get("span")
            matched = None
            for ex in merged:
                if "wacana" in (it["kategori"], ex["kategori"]):
                    continue
                ex_span = ex.get("span")
                # Jika span beririsan pada baris yang sama
                if it_span and ex_span:
                    if max(it_span[0], ex_span[0]) < min(it_span[1], ex_span[1]):
                        matched = ex
                        break
                    if it["kategori"].startswith("glosarium_") and ex["kategori"].startswith("glosarium_"):
                        continue
                # Fallback: pola teks serupa
                it_pola = str(it.get("pola", "")).strip().lower()
                ex_pola = str(ex.get("pola", "")).strip().lower()
                if it_pola == ex_pola or (len(it_pola) >= 4 and it_pola in ex_pola) or (len(ex_pola) >= 4 and ex_pola in it_pola):
                    matched = ex
                    break
            if matched:
                cur_ids = set(matched["id"].split(" / "))
                if it["id"] not in cur_ids:
                    matched["id"] = f"{matched['id']} / {it['id']}"
                if len(it.get("penjelasan", "")) > len(matched.get("penjelasan", "")):
                    matched["penjelasan"] = it["penjelasan"]
            else:
                merged.append(dict(it))
        consolidated.extend(merged)
    return consolidated



def fix_text(content, kalke_dict, glosarium_dict=None, kampus_dict=None, preset="umum"):
    """Lakukan perbaikan otomatis (autofix) untuk kesalahan leksikal deterministik.

    Hanya mengganti bentuk kata/frasa yang memiliki pemetaan 1-ke-1 pasti
    (misal: bentuk terikat EYD V, kata baku tunggal, dan verba transitif).
    Menghindari perubahan otomatis pada struktur kalimat majemuk yang ambigu.

    Return:
        (fixed_content, total_fixes, fix_log)
    """
    excluded = PRESET_EXCLUSIONS.get(preset.lower(), set())
    mapping = {}
    for category in kalke_dict["kategori"].values():
        for entry in category["entri"]:
            if entry["id"] not in excluded:
                for source, target in replacements(entry).items():
                    mapping[source] = (target, entry["id"])
    if not mapping:
        return content, 0, []

    choices = "|".join(map(re.escape, sorted(mapping, key=len, reverse=True)))
    matcher = re.compile(rf"(?<!\w)(?ai:{choices})(?!\w)")
    log = []
    result = []
    visible = mask_protected(content)
    offset = 0
    for number, line in enumerate(content.splitlines(True), 1):
        scan = visible[offset:offset + len(line)]
        offset += len(line)
        start = 0
        if not scan.lstrip("\ufeff \t").startswith("#"):
            for match in matcher.finditer(scan):
                original = match[0]
                target, rule = mapping[original.lower()]
                if original.isupper():
                    target = target.upper()
                elif original[0].isupper() and original[1:] == original[1:].lower():
                    target = target.capitalize()
                elif not original.islower():
                    continue
                if original == target:
                    continue
                result.extend((line[start:match.start()], target))
                start = match.end()
                log.append({"baris": number, "id": rule, "sebelum": original, "sesudah": target})
        result.append(line[start:])
    return "".join(result), len(log), log


def _format_saran(saran_raw):
    if isinstance(saran_raw, str):
        return saran_raw
    if len(saran_raw) == 1:
        return saran_raw[0]
    return " / ".join(saran_raw)


def filter_findings(findings, only_priorities=None, top_n=None):
    """Deduplikasi, saring berdasarkan prioritas, dan batasi ke N temuan teratas."""
    deduped = deduplicate_report_findings(findings)
    total_before = len(deduped)
    filtered = deduped

    if only_priorities:
        allowed = {p.strip().upper() for p in only_priorities if p.strip()}
        filtered = [f for f in filtered if klasifikasi_prioritas(f["kategori"]) in allowed]

    if top_n is not None:
        filtered = sorted(
            filtered,
            key=lambda f: (URUT_PRIORITAS.get(klasifikasi_prioritas(f["kategori"]), 9), f["baris"]),
        )[: max(0, top_n)]

    return filtered, total_before


def format_compact_report(findings, filename="", total_before_filter=None):
    """Format ringkas 1 baris per temuan untuk menghemat token agen AI."""
    label = filename or "Naskah"
    if not findings:
        if total_before_filter:
            return f"[✓] {label}: 0 temuan ditampilkan ({total_before_filter} temuan di luar filter)."
        return f"[✓] {label}: 0 temuan."

    counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    lines = [f"[{label}]"]
    for item in findings:
        prio = klasifikasi_prioritas(item["kategori"])
        counts[prio] = counts.get(prio, 0) + 1
        saran_val = _format_saran(item["saran"])
        lines.append(f'L{item["baris"]} [{prio}|{item["id"]}] "{item["pola"]}" -> "{saran_val}"')

    summary = (
        f"Total: {len(findings)} temuan "
        f"(HIGH={counts['HIGH']}, MEDIUM={counts['MEDIUM']}, LOW={counts['LOW']})"
    )
    if total_before_filter is not None and total_before_filter > len(findings):
        summary += f" (+{total_before_filter - len(findings)} temuan lain disembunyikan)"
    lines.append(summary)
    return "\n".join(lines)


def format_fix_diff(fix_log, filename=""):
    """Format hanya baris/frasa yang berubah dari autofix agar hemat token."""
    label = filename or "Naskah"
    if not fix_log:
        return f"[✓] {label}: 0 penggantian."

    lines = [f"[{label}]"]
    for entry in fix_log:
        lines.append(
            f'L{entry["baris"]} [{entry["id"]}] "{entry["sebelum"]}" -> "{entry["sesudah"]}"'
        )
    lines.append(f"Total: {len(fix_log)} perbaikan diterapkan.")
    return "\n".join(lines)


def extract_problem_lines(content, findings):
    """Ekstrak hanya baris asli yang memiliki temuan (1 baris per nomor baris unik)."""
    deduped = deduplicate_report_findings(findings)
    if not deduped:
        return "[✓] Tidak ada baris bermasalah."

    line_nums = sorted({item["baris"] for item in deduped})
    src_lines = content.splitlines()
    out = [f"L{ln}: {src_lines[ln - 1]}" for ln in line_nums if 1 <= ln <= len(src_lines)]
    return "\n".join(out) if out else "[✓] Tidak ada baris bermasalah."


def print_report(findings, filename=""):
    findings = deduplicate_report_findings(findings)

    print("=" * 72)
    print("  HUMANIZER ID - LAPORAN PEMERIKSAAN GAYA, KALKE, & ISTILAH BAKU")
    if filename:
        print(f"  Berkas: {filename}")
    print("=" * 72)

    if not findings:
        print("[✓] Tidak ditemukan penanda kalke, verba ringan, atau istilah asing tak baku.")
        print("    Naskah terbaca lugas dan memenuhi kaidah bahasa Indonesia terpadu.")
        print("=" * 72)
        return

    print(f"Ditemukan {len(findings)} pemicu editorial terdeteksi:\n")
    for idx, item in enumerate(findings, start=1):
        cat_label = item["kategori"].replace("_", " ").upper()
        saran_val = item["saran"] if isinstance(item["saran"], str) else " / ".join(item["saran"]) if not (len(item["saran"]) == 1) else item["saran"][0]
        saran_str = '"' + saran_val + '"' 
        pola_val = item["pola"]
        print(f"[{idx}] Baris {item['baris']} [{item['id']} - {cat_label}]")
        print(f'    Pola terdeteksi : "{pola_val}"')
        print(f"    Saran perbaikan : {saran_str}")
        print(f"    Catatan kaidah  : {item['penjelasan']}")
        snippet = item['kalimat'][:80] + "..." if len(item['kalimat']) > 80 else item['kalimat']
        print(f"    Kutipan teks    : {snippet}")
        print("-" * 72)

    print(f"Total temuan: {len(findings)} indikasi pola yang perlu ditinjau.")
    print("=" * 72)

def review_text(text, *, profile=None, preset=None, original=None, checks=(),
                data=None, only=None, top=None, kampus=None, requirements=None,
                citation_style=None, docx_path=None):
    """Run a read-only review. Filters affect display only, never the score."""
    from . import __version__
    if profile is not None and profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    if data is not None and kampus is not None:
        raise ValueError("Pass either kampus or preloaded data")
    kalke, glossary, campus = data if data is not None else load_data(kampus)
    is_unsia = (campus or {}).get("id") in unsia.IDS
    if is_unsia:
        campus = unsia.configure(campus, requirements, citation_style)
        citation_style = campus["citation_style"]
    elif requirements is not None:
        raise ValueError("Requirements need an UNSIA preset")
    preset = preset or (PROFILES[profile].preset if profile else "akademik" if is_unsia else "umum")
    if preset not in PRESET_EXCLUSIONS:
        raise ValueError(f"Unknown preset: {preset}")
    enabled = set(checks)
    if profile:
        enabled.update(PROFILES[profile].checks)
    unknown = enabled.difference(PROFILES["academic"].checks)
    if unknown:
        raise ValueError(f"Unknown checks: {sorted(unknown)}")
    if is_unsia:
        enabled.update(("cek_miring", "cek_tanda_baca"))
    if citation_style:
        enabled.add("cek_sitasi")
    findings = audit_text(text, kalke, glossary, campus, preset, discourse="cek_wacana" in enabled)
    selected, total = filter_findings(findings, only, top)
    result = {
        "schema_version": 1, "version": __version__, "preset": preset, "profile": profile,
        "total_findings": total, "shown_findings": len(selected), "findings": selected,
    }
    if is_unsia:
        result["campus"] = unsia.campus_review(text, campus, docx_path)
    if original is not None:
        result["comparison"] = compare_texts(original, text)
    if "cek_wacana" in enabled:
        result["rhythm"] = rhythm(text)
    if {"cek_sitasi", "score"} & enabled:
        result["citations"] = check_citations(text, citation_style or "auto")
        if is_unsia and campus["id"] == "unsia-tugas" and citation_style == "auto":
            result["citations"]["optional"] = True
    if "cek_miring" in enabled:
        result["italic_foreign"] = check_italic_foreign(text, glossary)
    if "cek_tanda_baca" in enabled:
        result["punctuation_conjunctions"] = check_punctuation_conjunctions(text)
    for key in ("italic_foreign", "punctuation_conjunctions"):
        for item in result.get(key, []):
            item["action"] = "suggest"
    if "score" in enabled:
        result["score"] = compute_readiness_score(
            text, deduplicate_report_findings(findings), citations=result["citations"],
            italic=result.get("italic_foreign", ()), punctuation=result.get("punctuation_conjunctions", ()),
        )
        if is_unsia and result["score"]["grade"] == "SIAP SUBMIT / BIMBINGAN":
            if result["campus"]["issues"]:
                result["score"]["grade"] = "PERIKSA PEDOMAN KAMPUS"
            elif campus["id"] == "unsia-ta":
                result["score"]["grade"] = "PERIKSA SYARAT MANUAL"
        if result.get("comparison", {}).get("needs_review"):
            result["score"]["grade"] = "PERIKSA PERUBAHAN MAKNA"
    return result


def _format_checks(result, filename):
    sections = []
    if "campus" in result:
        sections.append(unsia.format_campus(result["campus"]))
    if "comparison" in result:
        sections.append(format_comparison(result["comparison"]))
    for key, formatter in (("citations", format_citation_report),
                           ("italic_foreign", format_italic_report),
                           ("punctuation_conjunctions", format_punctuation_report),
                           ("score", format_score_report)):
        if key in result:
            sections.append(formatter(result[key], filename))
    if "rhythm" in result:
        r = result["rhythm"]
        sections.append(f"Paragraf: {r['paragraphs']} | Panjang kalimat: "
                        f"{r['sentence_words_min']}–{r['sentence_words_max']} kata")
    return "\n\n".join(sections)


def main():
    # Konsol Windows (cp1252) tidak selalu bisa mencetak panah dan simbol laporan;
    # paksa UTF-8 agar audit tidak gagal di tengah jalan saat menemukan kaidah.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    if sys.argv[1:] == ["--version"]:
        from . import __version__
        print(__version__)
        return
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        print("Pilihan tambahan:")
        print("    install          Pasang skill ke folder agen AI (Hermes/Claude Code/Antigravity); --target pilih satu, --with-references sertakan references/")
        print("    --fix            Lakukan perbaikan otomatis (autofix) pada bentuk leksikal deterministik")
        print("    --write, -w      Tulis hasil perbaikan langsung ke berkas asli (digunakan bersama --fix)")
        print("    --report         Tulis temuan bernomor ke humanizer/audit-NNN-YYYY-MM-DD.md (mode AFTER; naskah tidak diubah)")
        print("    --kampus <id>    Preset kampus, termasuk unsia, unsia-ta, unsia-tugas, ipb, ui")
        print("    --citation-style auto, ieee, atau author-year")
        print("    --requirements <berkas.json>  Aturan khusus dosen untuk preset UNSIA")
        print("    --profile <nama> Pilih proofread, academic, essay, atau business")
        print("    --compare <asal> Bandingkan penanda makna dengan naskah asal")
        print("    --preset <nama>  Preset domain audit: umum (default), akademik, dinas, jurnalistik")
        print("    --compact        Laporan ringkas 1 baris per temuan (hemat token untuk agen AI)")
        print("    --only <prio>    Saring prioritas temuan, mis. high atau high,medium (HIGH/MEDIUM/LOW)")
        print("    --top <N>        Batasi ke N temuan teratas berdasarkan prioritas tertinggi")
        print("    --diff           Tampilkan hanya selisih perbaikan (digunakan bersama --fix)")
        print("    --extract        Ekstrak hanya baris naskah yang mengandung temuan")
        print("    --cek-sitasi     Audit konsistensi sitasi in-text vs Daftar Pustaka & et al./dkk.")
        print("    --cek-miring     Deteksi istilah Inggris/asing non-KBBI yang belum dicetak miring (*italic*)")
        print("    --cek-tanda-baca Deteksi koma konjungsi, penghubung antarkalimat, & jenjang S-1/S-2/S-3")
        print("    --cek-wacana     Tinjau pengulangan dan acuan antarparagraf")
        print("    --score          Hitung Skor Kesiapan Akademik (0-100) & metrik panjang kalimat")
        print("    --json           Keluarkan hasil audit/sitasi/skor dalam format JSON terstruktur")
        sys.exit(0)

    options = parse_options(sys.argv[1:], PRESET_EXCLUSIONS)
    preset = options.preset
    if preset != "umum":
        print(f"[*] Preset domain aktif: {PRESET_LABELS[preset]}", file=sys.stderr)
    kampus_id = options.kampus
    filepath = options.file
    only_priorities, top_n = options.only, options.top
    discourse = options.cek_wacana
    compact_mode = options.compact

    try:
        kalke_dict, glosarium_dict, kampus_dict = load_data(kampus_id)
    except (ValueError, OSError) as exc:
        print(f"[!] {exc}", file=sys.stderr)
        sys.exit(2)

    if options.demo:
        sample_text = """
Di era digital yang berkembang dengan sangat pesat saat ini, pemrosesan bahasa alami memegang peranan yang sangat krusial.
Dalam penelitian ini peneliti melakukan implementasi arsitektur Transformer dan menguji performa cache database.
Dapat disampaikan bahwa situasi force majeure menghalangi proses deployment ke server backend.
Meskipun akurat, bukan berarti arsitektur ini tanpa kompromi performa.
## 1.1. Latar Belakang Penelitian
        """
        findings = audit_text(sample_text, kalke_dict, glosarium_dict, kampus_dict, preset, discourse=discourse)
        demo_label = f"Teks Demo (Preset Kampus: {kampus_id or 'Umum'})"
        if options.extract:
            selected, _ = filter_findings(findings, only_priorities, top_n)
            print(extract_problem_lines(sample_text, selected))
            return
        selected, total_before = filter_findings(findings, only_priorities, top_n)
        if compact_mode:
            print(format_compact_report(selected, demo_label, total_before))
        else:
            print("[*] Menjalankan demonstrasi pemindaian pada teks sampel lintas bidang...")
            print_report(selected, demo_label)
            if total_before > len(selected):
                print(f"(+{total_before - len(selected)} temuan lain disembunyikan oleh filter --only/--top)")
        return

    if not os.path.exists(filepath):
        print(f"[!] Berkas tidak ditemukan: {filepath}", file=sys.stderr)
        sys.exit(1)

    try:
        content, doc_type = read_document(filepath)
    except (ValueError, OSError) as exc:
        print(f"[!] {exc}", file=sys.stderr)
        sys.exit(1)

    if options.fix:
        if options.write and doc_type in ("docx", "tex"):
            print(
                f"[!] --write belum didukung untuk berkas .{doc_type} agar struktur dokumen tetap aman; gunakan --fix --diff atau --report.",
                file=sys.stderr,
            )
            sys.exit(1)
        fixed_content, fix_count, fix_log = fix_text(content, kalke_dict, glosarium_dict, kampus_dict, preset)
        if options.write:
            if compare_texts(content, fixed_content)["needs_review"]:
                sys.exit("Penanda makna berubah. Tinjau hasil --fix --diff sebelum menyunting.")
            if fix_count:
                with open(filepath, "w", encoding="utf-8", newline="") as f:
                    f.write(fixed_content)
            print(f"[✓] Berhasil memperbaiki {fix_count} temuan langsung pada berkas: {filepath}")
            if options.diff:
                print(format_fix_diff(fix_log, filepath))
        elif options.diff:
            print(format_fix_diff(fix_log, filepath))
        else:
            print(f"[*] Hasil autofix ({fix_count} penggantian diterapkan):\n")
            print(fixed_content)
        return

    original = None
    if options.compare:
        try:
            original, _ = read_document(options.compare)
        except (ValueError, OSError) as exc:
            sys.exit(str(exc))
    try:
        requirements = None
        if options.requirements:
            with open(options.requirements, encoding="utf-8") as stream:
                requirements = json.load(stream)
            if not isinstance(requirements, dict):
                raise ValueError("Requirements must be a JSON object")
        result = review_text(
            content, profile=options.profile, preset=preset, original=original,
            data=(kalke_dict, glosarium_dict, kampus_dict),
            checks=[key for key in PROFILES["academic"].checks if getattr(options, key)],
            only=only_priorities, top=top_n, citation_style=options.citation_style,
            requirements=requirements, docx_path=filepath if doc_type == "docx" else None,
        )
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
    selected = result["findings"]
    total_before = result["total_findings"]
    if options.json:
        print(json.dumps({"file": filepath, "doc_type": doc_type, **result}, ensure_ascii=False, indent=2))
        return
    if options.extract:
        print(extract_problem_lines(content, selected))
        return
    summary = _format_checks(result, filepath)
    if options.report:
        path = tulis_laporan(selected, filepath, summary=summary)
        print(f"[✓] Laporan audit bernomor ditulis: {path}")
        print(f"    Temuan: {len(selected)} dari {total_before}")
        return
    if summary:
        print(summary)
    if summary and not (compact_mode or discourse or options.compare):
        return
    if compact_mode or summary:
        print(format_compact_report(selected, filepath, total_before))
    else:
        print_report(selected, filepath)
        if total_before > len(selected):
            print(f"(+{total_before - len(selected)} temuan lain disembunyikan oleh filter --only/--top)")


if __name__ == "__main__":
    main()
