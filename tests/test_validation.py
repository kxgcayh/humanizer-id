import json
import pytest
from tools import validate_references as v


def test_reference_inventory():
    result = v.offline()
    assert result["rules"] >= 1118
    assert result["terms"] >= 233
    assert result["dois"] >= 19 and result["pasti_ids"] >= 19


@pytest.mark.parametrize("field,invalid", [
    ("id", ""), ("contoh_benar", "Perbaikan: ['a']"), ("saran_pengganti", []),
])
def test_bad_record_is_rejected(field, invalid):
    data = v.read("kalke-indonesia.json")
    next(iter(data["kategori"].values()))["entri"][0][field] = invalid
    with pytest.raises(ValueError):
        v.check_rules(data)


def test_reject_identical_examples():
    data = v.read("kalke-indonesia.json")
    entry = next(iter(data["kategori"].values()))["entri"][0]
    entry["contoh_benar"] = entry["contoh_salah"]
    with pytest.raises(ValueError, match="identical"):
        v.check_rules(data)


def test_crossref_mismatch_and_publisher_fallback(monkeypatch):
    monkeypatch.setattr(v.time, "sleep", lambda _: None)
    monkeypatch.setattr(v, "journal_index", lambda: {"10.5555/sample": "Original"})
    monkeypatch.setattr(v, "PUBLISHER", {"10.5555/new": ("sample", "Draft")})
    def fetch(url):
        if url == "sample":
            return b"<title>Draft | Journal</title> doi:10.5555/new"
        return json.dumps({"message": {"DOI": "10.5555/sample", "title": ["Original"]}}).encode()
    monkeypatch.setattr(v, "fetch", fetch)
    assert v.verify_journals() == {"crossref": 1, "publisher": 1}
    monkeypatch.setattr(v, "journal_index", lambda: {"10.5555/sample": "Wrong title"})
    with pytest.raises(ValueError, match="Check DOI"):
        v.verify_journals()


def test_nonstandard_form_needs_evidence(monkeypatch):
    monkeypatch.setattr(v.time, "sleep", lambda _: None)
    monkeypatch.setattr(v, "read", lambda _: [["IDK-001", "kbbi-izin", "idzin", "izin", ""]])
    monkeypatch.setattr(v, "fetch", lambda _: b"<h2>i.zin</h2>")
    with pytest.raises(ValueError, match="KBBI"):
        v.verify_spelling()
