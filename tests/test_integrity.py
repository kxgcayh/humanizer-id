import json
from pathlib import Path
import subprocess
import sys

import pytest

from humanizer_id import compare_texts
from humanizer_id.engine import PRESET_EXCLUSIONS
from humanizer_id.options import parse_options

CLI = Path(__file__).parents[1] / "scripts/audit.py"


@pytest.mark.parametrize("first,second,kind", [
    ("p < 0,05", "p > 0,05", "quantities"),
    ("3,5 kg", "3,5 mg", "quantities"),
    ("10% lalu 20%", "20% lalu 10%", "quantities"),
    ("tidak ada", "ada", "negation"),
    ("diharapkan dapat", "terbukti", "modality"),
    ("Sari (2024)", "Budi (2024)", "citations"),
    ("(Sari, 2024)", "(Budi, 2024)", "citations"),
    ("[4] dan [4]", "[4]", "citations"),
    ("“Baik”", "“Cukup”", "quotes"),
    ("https://contoh.id/a", "https://contoh.id/b", "links"),
])
def test_changed_markers(first, second, kind):
    report = compare_texts(first, second)
    assert report["needs_review"]
    assert kind in {item["category"] for item in report["changes"]}


def test_unchanged_markers():
    assert not compare_texts("Resiko dapat turun 5%.", "Risiko dapat turun 5%.")["needs_review"]


def test_academic_profile_compares_without_editing(tmp_path):
    source = tmp_path / "source.md"
    revision = tmp_path / "revision.md"
    source.write_text("Hasilnya mungkin naik 10%.", encoding="utf8")
    revision.write_text("Hasilnya pasti naik 15%.", encoding="utf8")
    args = [sys.executable, str(CLI), "--compare", str(source), str(revision), "--profile", "academic"]
    data = json.loads(subprocess.check_output(args + ["--json"], text=True))
    assert data["profile"] == "academic" and data["preset"] == "akademik"
    assert {"citations", "italic_foreign", "punctuation_conjunctions", "rhythm"} <= data.keys()
    assert data["comparison"]["needs_review"]
    assert data["score"]["grade"] == "PERIKSA PERUBAHAN MAKNA"
    assert "modality" in subprocess.check_output(args, text=True)
    assert revision.read_text(encoding="utf8") == "Hasilnya pasti naik 15%."


def test_profiles_respect_explicit_options():
    def parse(*args):
        return parse_options(["file.md", *args], PRESET_EXCLUSIONS)

    assert parse("--profile", "business").preset == "dinas"
    assert parse("--profile", "essay").cek_wacana
    assert not parse("--profile", "proofread").cek_wacana
    assert parse("--profile", "academic", "--preset", "umum").preset == "umum"
    for flags in [("--write",), ("--compare", "x", "--fix"), ("--preset",), ("--js",)]:
        with pytest.raises(SystemExit):
            parse(*flags)
