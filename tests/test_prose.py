import pytest

from humanizer_id.academic import compute_readiness_score, check_citations


@pytest.mark.parametrize("text,count", [
    ("Dr. Rina memeriksa data.", 1),
    ("Prof. Dr. A. Sari memeriksa data. Hasilnya baik.", 2),
    ("Hasil ini sesuai dengan temuan Sari dkk. (2024).", 1),
    ("Sari et al. (2024) melaporkan hasilnya.", 1),
    ("Hasil pengujian\nsesuai dugaan.", 1),
    ("Nilainya 3.14 dan 3,14. Lihat hlm. 5.", 2),
    ("Ada buku, pena, dll. Semua tersedia.", 2),
    ("# Judul\n\n- Baris pertama\n- Baris kedua\n## Referensi\nRina. 2024.", 2),
    ("```\nx = 3.\n```\n\nTeks biasa.", 1),
])
def test_sentences(text, count):
    assert compute_readiness_score(text, [])["sentence_count"] == count


def test_score_requires_body_and_accounts_for_citations():
    assert compute_readiness_score("# Judul", [])["score"] == 0
    body = "Menurut Sari (2024), hasilnya stabil."
    bad = compute_readiness_score(body, [])
    assert bad["score"] < 85 and bad["grade"] == "PERIKSA SITASI"
    assert bad["missing_citations"] == ["Sari (2024)"]
    good = compute_readiness_score(body + "\n\n## Referensi\nSari, A. 2024. Buku.", [])
    assert good["score"] == 100 and good["word_count"] == bad["word_count"]
    assert check_citations("`Sari (2024)`")["in_text_count"] == 0


def test_formatting_findings_have_separate_costs():
    metrics = compute_readiness_score("Contoh teks.", [], italic=[{}], punctuation=[{}])
    assert metrics["penalties"]["formatting"] == 6 and metrics["score"] == 94
