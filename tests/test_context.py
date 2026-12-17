import pytest

from humanizer_id.engine import audit_text, fix_text, load_data

DATA = load_data()


@pytest.mark.parametrize("source,rule", [
    ("Metodologi adalah ilmu tentang metode.", "BAK-006"),
    ("Arkeolog menemukan ujung tombak di dalam gua.", "KLK-006"),
    ("Ujung tombak itu berkarat.", "KLK-006"),
    ("Ia berlari sementara orang lain berjalan.", "JRN18-008"),
    ("Di mana loket reservasi?", "BSE-002"),
    ("Ia bertanya di mana letak apotek.", "CX11-001"),
])
def test_contextual_exceptions(source, rule):
    assert rule not in {f["id"] for f in audit_text(source, *DATA)}
    assert fix_text(source, *DATA)[1] == 0


def test_later_use_is_still_reviewed():
    text = "Di mana loketnya? Ini kasus di mana data hilang."
    hit, = [f for f in audit_text(text, *DATA) if f["id"] == "BSE-002"]
    assert hit["span"][0] == text.rindex("di mana")
    text = "Ia mengasah ujung tombak. Riset menjadi ujung tombak inovasi."
    hit, = [f for f in audit_text(text, *DATA) if f["id"] == "KLK-006"]
    assert hit["span"][0] == text.rindex("ujung tombak")


def test_known_entities_paths_and_adjacent_prose():
    prefix = "Institut Teknologi Sepuluh Nopember memakai resiko.csv di /data/kwalitas.txt."
    text = prefix + " Uji resiko pada Nopember."
    assert fix_text(text, *DATA)[0] == prefix + " Uji risiko pada November."
    assert not audit_text(prefix, *DATA)


def test_preposition_requires_phrase_level_review():
    hits = audit_text("Tim memberikan bantuan kepada korban.", *DATA)
    hit, = [f for f in hits if f["id"] == "VRB-010"]
    assert hit["action"] == "review" and hit["saran"] != ["membantu"]
