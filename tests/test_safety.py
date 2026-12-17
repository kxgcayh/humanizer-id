import json
import subprocess
import sys
from pathlib import Path

from humanizer_id.engine import audit_text, fix_text, load_data

DATA = load_data()
CLI = Path(__file__).parents[1] / "scripts/audit.py"
CASES = [
    "Arkeolog menemukan ujung tombak di dalam gua.",
    "Yang mana yang Anda pilih?",
    "“Resiko ini nyata,” kata Rina.",
    "https://contoh.id/resiko",
    "`resiko`",
    "Model A lebih akurat, sedangkan model B lebih cepat.",
    "Metodologi adalah ilmu tentang metode.",
    "Pada zaman dahulu kala, hiduplah seorang petani.",
    "Ia berlari sementara orang lain berjalan.",
    "Ketua tim memberikan bantuan kepada korban.",
]


def test_contextual_fixes_are_opt_in():
    for text in CASES:
        assert fix_text(text, *DATA, "akademik") == (text, 0, [])


def test_correct_examples_and_second_pass_are_untouched():
    entries = [e for cat in DATA[0]["kategori"].values() for e in cat["entri"]
               if not e["pola"].startswith("[telaah]")]
    assert len(entries) >= 964
    for key in ("contoh_salah", "contoh_benar"):
        source = "\n".join(e[key] for e in entries)
        fixed, count, log = fix_text(source, *DATA, "akademik")
        if key == "contoh_benar":
            assert fixed == source and not count and not log
        else:
            assert count > 50
        assert fix_text(fixed, *DATA, "akademik") == (fixed, 0, [])


def test_protected_segments_and_visible_text():
    source = ('# Resiko\n```python\nresiko\n```\n~~~\nresiko\n~~~\n> resiko\n'
              '"resiko" “resiko\nresiko” `resiko` [link](resiko) resiko@example.id '
              'https://example.id/resiko dan resiko.\nDaftar Pustaka\nresiko')
    fixed, count, log = fix_text(source, *DATA)
    assert fixed == source.replace("dan resiko.", "dan risiko.")
    assert count == 1 and log[0]["baris"] == 10
    hits = [i for i in audit_text(source, *DATA) if i["id"] == "BAK-008"]
    assert len(hits) == 1 and hits[0]["baris"] == 10 and hits[0]["action"] == "autofix"


def test_json_banners_and_write_preserve_newlines(tmp_path):
    doc = tmp_path / "test.md"
    doc.write_bytes(b"Resiko.\r\nRESIKO.\r\n")
    args = [sys.executable, str(CLI), str(doc)]
    run = subprocess.run(args + ["--preset", "akademik", "--kampus", "ipb", "--json"],
                         capture_output=True, text=True, check=True)
    assert json.loads(run.stdout)["total_findings"] >= 2
    subprocess.run(args + ["--fix", "--write"], check=True)
    assert doc.read_bytes() == b"Risiko.\r\nRISIKO.\r\n"
