#!/usr/bin/env python3
"""
Humanizer ID - Skrip Pemindai Kalke, Verba Ringan, & Istilah Lintas Bidang
Lisensi: MIT | Penulis: Hafizh Muzani (apissaj)
Repositori: https://github.com/apissaj/humanizer-id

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
from .discourse import check_discourse, rhythm
from .protection import mask_protected
from .policy import action, replacements
from .readers import read_document
from .report import URUT_PRIORITAS, klasifikasi_prioritas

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

    if kampus_id and os.path.exists(kampus_path):
        with open(kampus_path, "r", encoding="utf-8") as f:
            kampus_dict = json.load(f).get("kampus", {}).get(kampus_id.lower())
            if kampus_dict:
                print(f"[*] Preset kampus aktif: {kampus_dict.get('nama')} ({kampus_id})", file=sys.stderr)
            else:
                print(f"[!] Preset kampus '{kampus_id}' tidak ditemukan di pedoman-kampus.json", file=sys.stderr)

    return kalke_dict, glosarium_dict, kampus_dict

@functools.lru_cache(maxsize=4096)
def _compile_word_pattern(pattern_str, case_sensitive=False):
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(r'\b' + re.escape(pattern_str.strip()) + r'\b', flags)


def audit_text(text, kalke_dict, glosarium_dict, kampus_dict=None, preset="umum", *, discourse=False):
    findings = []
    lines = text.splitlines()
    scan_lines = mask_protected(text, single_terms=True).splitlines()
    editable = mask_protected(text).splitlines()

    # Pre-resolve exclusions and compiled regex scanners once per audit call
    excluded_ids = PRESET_EXCLUSIONS.get(str(preset).lower(), set())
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
                    m = rgx.search(clean_line)
                    if m:
                        matched = True
                        span = m.span()
                        break
            else:
                m = word_rgx.search(clean_line)
                if m:
                    matched = True
                    span = m.span()
            if matched:
                findings.append({
                    "baris": line_idx,
                    "kategori": cat_key,
                    "id": entry["id"],
                    "pola": entry["pola"],
                    "saran": entry["saran_pengganti"],
                    "penjelasan": entry["penjelasan"],
                    "kalimat": lines[line_idx - 1].strip(),
                    "action": (action(entry, m[0]) if editable[line_idx-1].strip()[slice(*span)] == m[0] else "review"),
                    "span": span
                })

        # 2. Scan Glosarium Lintas Bidang (Istilah Asing Belum Dibakukan & Ungkapan Jenuh)
        for glos_kat, glos_id, item, regex in glos_scanners:
            if regex.search(clean_line):
                findings.append({
                    "baris": line_idx,
                    "kategori": glos_kat,
                    "id": glos_id,
                    "pola": item["asing"],
                    "saran": [item["baku"]],
                    "penjelasan": item.get("catatan", "Padanan istilah resmi bahasa Indonesia."),
                    "kalimat": lines[line_idx - 1].strip()
                })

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
                elif original[0].isupper():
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

def main():
    # Konsol Windows (cp1252) tidak selalu bisa mencetak panah dan simbol laporan;
    # paksa UTF-8 agar audit tidak gagal di tengah jalan saat menemukan kaidah.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        print("Pilihan tambahan:")
        print("    install          Pasang skill ke folder agen AI (Hermes/Claude Code/Antigravity); --target pilih satu, --with-references sertakan references/")
        print("    --fix            Lakukan perbaikan otomatis (autofix) pada bentuk leksikal deterministik")
        print("    --write, -w      Tulis hasil perbaikan langsung ke berkas asli (digunakan bersama --fix)")
        print("    --report         Tulis temuan bernomor ke humanizer/audit-NNN-YYYY-MM-DD.md (mode AFTER; naskah tidak diubah)")
        print("    --kampus <id>    Gunakan aturan format spesifik kampus (ui, itb, ugm, its, ipb, undip, unpad, unair, ub, telkom, udinus)")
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

    args = sys.argv[1:]

    # Parse --fix, --write, --compact, --diff, --extract, --cek-sitasi, --cek-miring, --cek-tanda-baca, --score, --json flags
    discourse = "--cek-wacana" in args
    if discourse:
        args.remove("--cek-wacana")
    do_fix = False
    write_in_place = False
    compact_mode = False
    diff_mode = False
    extract_mode = False
    cek_sitasi = False
    cek_miring = False
    cek_tanda_baca = False
    score_mode = False
    json_mode = False
    if "--fix" in args:
        do_fix = True
        args.remove("--fix")
    if "--write" in args:
        write_in_place = True
        args.remove("--write")
    if "-w" in args:
        write_in_place = True
        args.remove("-w")
    if "--compact" in args:
        compact_mode = True
        args.remove("--compact")
    if "--diff" in args:
        diff_mode = True
        args.remove("--diff")
    if "--extract" in args:
        extract_mode = True
        args.remove("--extract")
    if "--cek-sitasi" in args:
        cek_sitasi = True
        args.remove("--cek-sitasi")
    if "--cek-miring" in args:
        cek_miring = True
        args.remove("--cek-miring")
    if "--cek-tanda-baca" in args:
        cek_tanda_baca = True
        args.remove("--cek-tanda-baca")
    if "--score" in args:
        score_mode = True
        args.remove("--score")
    if "--json" in args:
        json_mode = True
        args.remove("--json")

    # Parse --only flag
    only_priorities = None
    if "--only" in args:
        idx = args.index("--only")
        if idx + 1 >= len(args):
            print("[!] --only membutuhkan nilai prioritas (mis. high atau high,medium).", file=sys.stderr)
            sys.exit(1)
        raw_only = args[idx + 1]
        args.pop(idx + 1)
        args.pop(idx)
        parsed_only = [p.strip().upper() for p in raw_only.split(",") if p.strip()]
        invalid = [p for p in parsed_only if p not in URUT_PRIORITAS]
        if not parsed_only or invalid:
            print(f"[!] Prioritas tidak dikenal: '{raw_only}'. Opsi: HIGH, MEDIUM, LOW", file=sys.stderr)
            sys.exit(1)
        only_priorities = set(parsed_only)

    # Parse --top flag
    top_n = None
    if "--top" in args:
        idx = args.index("--top")
        if idx + 1 >= len(args):
            print("[!] --top membutuhkan angka bulat positif.", file=sys.stderr)
            sys.exit(1)
        raw_top = args[idx + 1]
        args.pop(idx + 1)
        args.pop(idx)
        try:
            top_n = int(raw_top)
            if top_n < 1:
                raise ValueError
        except ValueError:
            print(f"[!] Nilai --top harus bilangan bulat >= 1, bukan '{raw_top}'.", file=sys.stderr)
            sys.exit(1)

    # Parse --report (mode AFTER: laporan bernomor, naskah tidak diubah)
    report_dir = None
    if "--report" in args:
        report_dir = "humanizer"
        args.remove("--report")

    # Parse --preset flag
    preset = "umum"
    if json_mode and (do_fix or report_dir or extract_mode or "--demo" in args):
        sys.exit("--json hanya tersedia untuk audit berkas.")
    if "--preset" in args:
        idx = args.index("--preset")
        if idx + 1 < len(args):
            preset = args[idx + 1].lower()
            args.pop(idx + 1)
            args.pop(idx)
            if preset not in PRESET_EXCLUSIONS:
                print(f"[!] Preset '{preset}' tidak dikenal. Opsi: {', '.join(PRESET_EXCLUSIONS.keys())}", file=sys.stderr)
                sys.exit(1)
            print(f"[*] Preset domain aktif: {PRESET_LABELS[preset]}", file=sys.stderr)

    # Parse --kampus flag
    kampus_id = None
    if "--kampus" in args:
        idx = args.index("--kampus")
        if idx + 1 < len(args):
            kampus_id = args[idx + 1]
            args.pop(idx + 1)
            args.pop(idx)

    try:
        kalke_dict, glosarium_dict, kampus_dict = load_data(kampus_id)
    except FileNotFoundError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        sys.exit(2)

    if report_dir is not None:
        if args and args[0] == "--demo":
            print("[!] --report tidak berlaku untuk --demo.", file=sys.stderr)
            sys.exit(1)
        if not args:
            print("[!] --report butuh berkas naskah.", file=sys.stderr)
            sys.exit(1)
        filepath = args[0]
        if not os.path.exists(filepath):
            print(f"[!] Berkas tidak ditemukan: {filepath}", file=sys.stderr)
            sys.exit(1)
        try:
            content, _doc_type = read_document(filepath)
        except ValueError as exc:
            print(f"[!] {exc}", file=sys.stderr)
            sys.exit(1)
        from .report import tulis_laporan
        findings = audit_text(content, kalke_dict, glosarium_dict, kampus_dict, preset, discourse=discourse)
        report_path = tulis_laporan(findings, filepath, report_dir)
        print(f"[✓] Laporan audit bernomor ditulis: {report_path}")
        print(f"    Temuan: {len(findings)} (prioritas HIGH/MEDIUM/LOW di laporan)")
        return

    if args and args[0] == "--demo":
        sample_text = """
Di era digital yang berkembang dengan sangat pesat saat ini, pemrosesan bahasa alami memegang peranan yang sangat krusial.
Dalam penelitian ini peneliti melakukan implementasi arsitektur Transformer dan menguji performa cache database.
Dapat disampaikan bahwa situasi force majeure menghalangi proses deployment ke server backend.
Meskipun akurat, bukan berarti arsitektur ini tanpa kompromi performa.
## 1.1. Latar Belakang Penelitian
        """
        findings = audit_text(sample_text, kalke_dict, glosarium_dict, kampus_dict, preset, discourse=discourse)
        demo_label = f"Teks Demo (Preset Kampus: {kampus_id or 'Umum'})"
        if extract_mode:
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

    if not args:
        print("[!] Tentukan berkas yang ingin diperiksa.", file=sys.stderr)
        sys.exit(1)

    filepath = args[0]
    if not os.path.exists(filepath):
        print(f"[!] Berkas tidak ditemukan: {filepath}", file=sys.stderr)
        sys.exit(1)

    try:
        content, doc_type = read_document(filepath)
    except ValueError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        sys.exit(1)

    if do_fix:
        if write_in_place and doc_type in ("docx", "tex"):
            print(
                f"[!] --write belum didukung untuk berkas .{doc_type} agar struktur dokumen tetap aman; gunakan --fix --diff atau --report.",
                file=sys.stderr,
            )
            sys.exit(1)
        fixed_content, fix_count, fix_log = fix_text(content, kalke_dict, glosarium_dict, kampus_dict, preset)
        if write_in_place:
            with open(filepath, "w", encoding="utf-8", newline="") as f:
                f.write(fixed_content)
            print(f"[✓] Berhasil memperbaiki {fix_count} temuan langsung pada berkas: {filepath}")
            if diff_mode:
                print(format_fix_diff(fix_log, filepath))
        elif diff_mode:
            print(format_fix_diff(fix_log, filepath))
        else:
            print(f"[*] Hasil autofix ({fix_count} penggantian diterapkan):\n")
            print(fixed_content)
        return

    findings = audit_text(content, kalke_dict, glosarium_dict, kampus_dict, preset, discourse=discourse)
    if extract_mode:
        selected, _ = filter_findings(findings, only_priorities, top_n)
        print(extract_problem_lines(content, selected))
        return

    selected, total_before = filter_findings(findings, only_priorities, top_n)
    checks = {}
    if discourse:
        checks["rhythm"] = rhythm(content)
    if cek_sitasi or score_mode:
        checks["citations"] = check_citations(content)
    if cek_miring:
        checks["italic_foreign"] = check_italic_foreign(content, glosarium_dict)
    if cek_tanda_baca:
        checks["punctuation_conjunctions"] = check_punctuation_conjunctions(content)
    if score_mode:
        checks["score"] = compute_readiness_score(
            content, deduplicate_report_findings(findings), citations=checks["citations"],
            italic=checks.get("italic_foreign", ()), punctuation=checks.get("punctuation_conjunctions", ()),
        )
    if json_mode:
        payload = {
            "file": filepath,
            "doc_type": doc_type,
            "total_findings": total_before,
            "shown_findings": len(selected),
            "findings": selected,
        }
        payload.update(checks)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    if cek_sitasi or cek_miring or cek_tanda_baca or score_mode:
        if cek_sitasi:
            print(format_citation_report(checks["citations"], filepath))
        if cek_miring:
            print(format_italic_report(checks["italic_foreign"], filepath))
        if cek_tanda_baca:
            print(format_punctuation_report(checks["punctuation_conjunctions"], filepath))
        if score_mode:
            print(format_score_report(checks["score"], filepath))
        if compact_mode or discourse:
            print(format_compact_report(selected, filepath, total_before))
        return

    if compact_mode:
        print(format_compact_report(selected, filepath, total_before))
    else:
        print_report(selected, filepath)
        if total_before > len(selected):
            print(f"(+{total_before - len(selected)} temuan lain disembunyikan oleh filter --only/--top)")

if __name__ == "__main__":
    main()
