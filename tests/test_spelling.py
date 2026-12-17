from humanizer_id.engine import audit_text, fix_text, load_data, review_text

DATA = load_data()


def test_reviewed_variants_against_mustakim_2019():
    # Bentuk dan Pilihan Kata, pp. 67–68. Keep English words ambiguous in isolation.
    pairs = {
        "akte": "akta", "aktifitas": "aktivitas", "analisa": "analisis", "beaya": "biaya",
        "diagnosa": "diagnosis", "effektif": "efektif", "efektip": "efektif", "effisien": "efisien",
        "Pebruari": "Februari", "photo copi": "fotokopi", "foto copy": "fotokopi",
        "hipotesa": "hipotesis", "jadual": "jadwal", "Jum’at": "Jumat", "kwalitas": "kualitas",
        "kwantitas": "kuantitas", "kwitansi": "kuitansi", "methode": "metode", "metoda": "metode",
        "Nopember": "November", "obyek": "objek", "prosen": "persen", "prosentase": "persentase",
        "produktifitas": "produktivitas", "Rabo": "Rabu", "Rebo": "Rabu", "resiko": "risiko", "sistim": "sistem",
        "tehnik": "teknik", "technik": "teknik",
    }
    for source, target in pairs.items():
        assert fix_text(source, *DATA)[0] == target
        assert fix_text(target, *DATA) == (target, 0, [])
    for source in ("photo", "questioner"):
        assert audit_text(source, *DATA)
        assert fix_text(source, *DATA)[1] == 0


def test_spelling_is_safe_in_context():
    source = "Kwalitas KWALITAS, ijin, jadual Jum'at. “Kwalitas” `ijin` https://x.id/kwalitas"
    expected = "Kualitas KUALITAS, izin, jadwal Jumat. “Kwalitas” `ijin` https://x.id/kwalitas"
    assert fix_text(source, *DATA)[0] == expected
    hit = review_text("Kwalitas produk meningkat.")["findings"][0]
    assert hit["action"] == "autofix"


def test_percent_unit_spelling_preserves_value():
    from humanizer_id import compare_texts
    assert not compare_texts("80 prosen", "80 persen")["needs_review"]
    assert compare_texts("80 prosen", "90 persen")["needs_review"]
    assert compare_texts("80 prosen", "80")["needs_review"]


def test_fork_spelling_data():
    from tools.build_data import build, read
    build()
    for key, source, old, new, example in read("spelling/reviewed.json"):
        expected = example.format(word=old if old == "survey" else new)
        assert fix_text(example.format(word=old), *DATA)[0] == expected
        assert fix_text(example.format(word=new), *DATA)[1] == 0
        assert fix_text(f"“{old}”", *DATA)[1] == 0
