import pytest

from humanizer_id.academic import check_citations, compute_readiness_score, format_citation_report


def test_numbered_citations_and_ranges():
    text = ("Bandingkan [1], [2]–[4], dan [1, 3-4]. `contoh [9]`\n"
            "## DAFTAR PUSTAKA\n[1] A. Budi, 2024.\n[2] B. Sari,\nBuku, 2022.\n"
            "[3] C. Dedi, 2020.\n[4] D. Eka, 2019.")
    result = check_citations(text)
    assert result["style"] == "ieee"
    assert result["in_text_count"] == result["bibliography_count"] == 4
    assert not result["issues"] and not result["missing_in_bibliography"]
    assert not result["uncited_in_bibliography"]
    assert "IEEE" in format_citation_report(result)


def test_missing_unused_duplicate_and_order():
    text = "Data [2] dan [1], juga [4].\nReferensi\n[1] A.\n[1] B.\n[3] C."
    result = check_citations(text)
    assert result["missing_in_bibliography"] == ["[2]", "[4]"]
    assert result["uncited_in_bibliography"] == ["[3]"]
    assert result["duplicate_numbers"] == ["[1]"]
    assert len(result["issues"]) >= 3
    assert compute_readiness_score(text, [])["grade"] == "PERIKSA SITASI"
    assert "bersih" not in format_citation_report(result)


@pytest.mark.parametrize("bad", ["[0]", "[5-2]", "[1]-[999999999]", "[1,]", "[1–99999]"])
def test_bad_ranges_are_flagged(bad):
    result = check_citations("Studi " + bad, style="ieee")
    assert result["issues"] and result["in_text_count"] == 0


def test_style_overrides_and_mixed_references():
    assert check_citations("Sari (2023) menguji data.")["style"] == "author-year"
    assert check_citations("Sari (2023) menguji data.", "ieee")["issues"]
    assert check_citations("Sari (2023) dan data [1].")["issues"]
    assert check_citations("Artikel [1].", "author-year")["issues"]
    with pytest.raises(ValueError):
        check_citations("data", "unknown")


def test_empty_bibliography_entry_and_continuation():
    text = "Studi [1] dan [2].\nDaftar Pustaka\n[1]\n[2]\nPenulis, 2024."
    assert check_citations(text)["issues"] == ["Entri [1] tidak berisi rujukan."]
