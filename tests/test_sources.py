from types import SimpleNamespace
import json

import pytest

from tools import fetch_books, fetch_journals
from tools.extract_rules import candidates


def test_book_search(monkeypatch):
    page = b'<a href="http://repositori.kemendikdasmen.go.id/123/"><em>A &amp; B</em></a>'
    monkeypatch.setattr(fetch_books, "fetch", lambda url: page)
    assert fetch_books.search("buku", 1)[0]["title"] == "A & B"


def test_public_download(monkeypatch, tmp_path):
    pdf = b"%PDF-1.7\n%%EOF"
    doc = {"pos": 1, "main": "buku satu.pdf", "mime_type": "application/pdf", "security": "public"}
    meta = {"eprintid": 23, "title": "Buku", "documents": [doc]}
    def get(url, **kwargs):
        return pdf if url.endswith("buku%20satu.pdf") else json.dumps(meta).encode()
    monkeypatch.setattr(fetch_books, "fetch", get)
    path = tmp_path / "test.pdf"
    assert "pdf" in fetch_books.record(23) and not path.exists()
    assert len(fetch_books.record(23, path)["sha256"]) == 64
    with pytest.raises(FileExistsError):
        fetch_books.record(23, path)
    doc["security"] = "restricted"
    with pytest.raises(ValueError):
        fetch_books.record(23, path)


def test_journal_metadata(monkeypatch):
    row = {"id": "W123", "title": "Ejaan", "publication_year": 2023, "best_oa_location": None}
    monkeypatch.setattr(fetch_journals, "fetch", lambda url: json.dumps({"results": [row]}))
    assert fetch_journals.resolve(SimpleNamespace(query="ejaan", limit=1))[0]["license"] is None


def test_candidates_preserve_direction():
    row, = candidates("header\nkwalitas -> kualitas", "BPK", 68)
    table, = candidates("| Baku | Tidak Baku |\n| kualitas | kwalitas |", "BPK", 68, True)
    assert row == table and row["status"] == "unreviewed" and row["original"] == "kwalitas"


def test_pdf_alternatives():
    rows = list(candidates("Baku  Tidak Baku\nefektif  effektif, efektip", "sample", 78, True))
    assert [r["original"] for r in rows] == ["effektif", "efektip"]
