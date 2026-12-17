from humanizer_id.engine import load_data, fix_text, review_text
from tools.build_data import read


def test_terms_carry_sources_and_remain_advisory():
    data = load_data()
    for term, equivalent, key in read("vocabulary/it.json"):
        text = f"Gunakan {term}."
        result = review_text(text, data=data, checks=["cek_miring"])
        match, = [item for item in result["findings"] if item.get("pasti_id") == key]
        assert match["saran"] == [equivalent] and match["action"] == "suggest"
        assert equivalent in result["italic_foreign"][0]["saran"]
        assert fix_text(text, *data)[1] == 0
        assert not review_text(f"`{term}`", data=data)["findings"]


def test_precise_technical_phrase():
    terms = review_text("Gunakan web browser.")["findings"]
    assert [t["pola"] for t in terms] == ["web browser"]
    terms = review_text("Gunakan web browser. Tutup browser.")["findings"]
    assert [t["pola"] for t in terms] == ["web browser", "browser"]
