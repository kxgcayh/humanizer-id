import json
from pathlib import Path
import subprocess
import sys

import pytest

from humanizer_id import __version__, compare_texts, review_text

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/audit.py"
SAMPLE = "Menurut Sari (2024), resiko mungkin naik 10%.\n\nMahasiswa berfikir kritis."


def test_api_and_cli_share_review_and_filters(tmp_path):
    path = tmp_path / "sample.md"
    path.write_text(SAMPLE, encoding="utf8")
    review = review_text(SAMPLE, profile="academic", top=1)
    full = review_text(SAMPLE, profile="academic")
    assert review["score"] == full["score"]
    assert review["shown_findings"] == 1 < review["total_findings"]
    assert review["schema_version"] == 1 and review["version"] == __version__
    cli = subprocess.check_output([sys.executable, str(CLI), str(path), "--profile", "academic",
                                   "--json", "--top", "1"], text=True)
    assert json.loads(cli) == {"file": str(path), "doc_type": "text", **json.loads(json.dumps(review))}


def test_numbered_report_includes_checks(tmp_path):
    path = tmp_path / "draft.md"
    original = tmp_path / "original.md"
    path.write_text(SAMPLE, encoding="utf8")
    original.write_text(SAMPLE.replace("10%", "5%"), encoding="utf8")
    subprocess.run([sys.executable, str(CLI), str(path), "--profile", "academic",
                    "--report", "--compare", str(original)], cwd=tmp_path, check=True)
    report, = (tmp_path / "humanizer").glob("audit-*.md")
    text = report.read_text(encoding="utf8")
    assert all(s in text for s in ("Sari (2024)", "PERIKSA PERUBAHAN MAKNA", "quantities", "autofix"))
    assert path.read_text(encoding="utf8") == SAMPLE


def test_modality_spelling_and_scale():
    assert not compare_texts("Cendrung naik 5 milyar.", "Cenderung naik 5 miliar.")["needs_review"]
    assert compare_texts("Cendrung naik.", "Naik.")["needs_review"]
    assert compare_texts("5 miliar", "5 juta")["needs_review"]


def test_bad_parameters():
    for options in ({"profile": "new"}, {"preset": "x"}, {"checks": ["typo"]}):
        with pytest.raises(ValueError):
            review_text(SAMPLE, **options)


def test_benchmark_measures_both_coverage_and_safety():
    stats = json.loads(subprocess.check_output([sys.executable, str(ROOT / "scripts/benchmark.py")]))
    assert stats["active_examples"] >= 964 and stats["control_examples"] >= 36
    assert stats["exact_reference_edits"] >= 94
    assert not stats["unexpected_clean_edits"] and not stats["non_idempotent"] and not stats["marker_changes"]
