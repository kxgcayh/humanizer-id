import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import pytest

from humanizer_id import review_text
from humanizer_id.engine import load_data

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / "scripts/audit.py")]
BODY = """ABSTRAK
Data dianalisis untuk mengukur waktu tunggu.
Kata kunci: data, waktu

ABSTRACT
Data were analyzed to measure waiting time.
Keywords: data, time

BAB I PENDAHULUAN
Waktu tunggu dicatat setiap hari [1].
DAFTAR PUSTAKA
[1] A. Budi, “Contoh,” Jurnal, 2024."""


def run(*args, **kwargs):
    return subprocess.run(CLI + list(args), capture_output=True, text=True, **kwargs)


def test_distinct_presets_and_data_parity():
    path = Path("data/pedoman-kampus.json")
    assert (ROOT / path).read_bytes() == (ROOT / "humanizer_id" / path).read_bytes()
    assert "Sebelas Maret" in load_data("uns")[2]["nama"]
    assert load_data("unsia-ta")[2]["margin_cm"] == {"kiri": 4, "kanan": 3, "atas": 3, "bawah": 3}
    for name in ["unsia", "unsia-ta", "unsia-tugas"]:
        r = review_text(BODY, kampus=name, profile="academic")
        assert not r["campus"]["issues"]
        assert r["campus"]["id"] == name
        assert r["citations"]["in_text_count"] == r["citations"]["bibliography_count"] == 1
        assert r["campus"]["formatting"] == ("unavailable" if name == "unsia-ta" else "not_requested")
    assert review_text(BODY, kampus="unsia-ta", checks=["score"])["score"]["grade"] != "SIAP SUBMIT / BIMBINGAN"


def test_assignment_and_general_scopes():
    text = "Saya membaca buku Sari (2024).\nDaftar Pustaka\nSari, A. 2024. Buku."
    tugas = review_text(text, kampus="unsia-tugas")
    assert tugas["citations"]["style"] == "author-year" and not tugas["campus"]["issues"]
    assert "MKI-001" not in {f["id"] for f in tugas["findings"]}
    general = review_text(text, kampus="unsia")
    assert [i["id"] for i in general["campus"]["issues"]] == ["UNSIA-PERSON"]
    thesis = review_text(text, kampus="unsia-ta", checks=["score"])
    assert thesis["citations"]["style"] == "ieee"
    assert thesis["score"]["grade"] == "PERIKSA SITASI"
    assert not review_text("“Saya datang,” katanya.", kampus="unsia")["campus"]["issues"]


def test_abstract_limits_and_keywords():
    bad = BODY.replace("Data dianalisis", "Data [1].\n\n" + "data " * 201)
    bad = bad.replace("data, waktu", "z, a, b, c, d, e").replace("Keywords: data, time", "")
    r = review_text(bad, kampus="unsia-ta")
    codes = {i["id"] for i in r["campus"]["issues"]}
    assert {"UNSIA-WORDS", "UNSIA-ORDER", "UNSIA-REFERENCE", "UNSIA-PARAGRAPH", "UNSIA-KEYWORDS"} <= codes
    edge = BODY.replace("Data dianalisis untuk mengukur waktu tunggu.", "data " * 200)
    assert not review_text(edge, kampus="unsia-ta")["campus"]["issues"]


def test_lecturer_requirements_are_local(tmp_path):
    doc = tmp_path / "draft.md"
    doc.write_text("Saya membaca Sari (2020).\nDaftar Pustaka\nSari, A. 2020. Buku.", encoding="utf8")
    rules = tmp_path / "rules.json"
    rules.write_text(json.dumps({"formal": True, "citation_style": "ieee"}))
    args = [doc, "--kampus", "unsia-tugas", "--requirements", rules, "--citation-style", "author-year"]
    r = json.loads(run(*args, "--json", check=True).stdout)
    assert r["citations"]["style"] == "author-year" and r["campus"]["issues"]
    run(*args, "--report", cwd=tmp_path, check=True)
    report, = (tmp_path / "humanizer").glob("*.md")
    assert "UNSIA-PERSON" in report.read_text(encoding="utf8")
    assert not load_data("unsia-tugas")[2]["formal"]
    assert run(doc, "--kampus", "unsia-typo").returncode != 0
    rules.write_text('{"font_size": 10}')
    assert run(*args).returncode != 0


@pytest.mark.parametrize("rules", [{"spacing": -1}, {"formal": "no"}, {"margin_cm": {"top": 4}},
                                   {"font_pt": True}, {"citation_style": "unknown"}])
def test_reject_malformed_overrides(rules):
    with pytest.raises(ValueError):
        review_text(BODY, kampus="unsia", requirements=rules)


def word_fixture(path, *, wrong=False):
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    style = f"""<w:styles {ns}>
    <w:docDefaults><w:rPrDefault><w:rPr><w:sz w:val="24"/></w:rPr></w:rPrDefault></w:docDefaults>
    <w:style w:type="paragraph" w:styleId="Normal" w:default="1">
      <w:pPr><w:jc w:val="both"/><w:ind w:firstLine="850"/><w:spacing w:line="360"/></w:pPr>
      <w:rPr><w:rFonts w:ascii="Times New Roman"/></w:rPr>
    </w:style>
    <w:style w:type="paragraph" w:styleId="Body"><w:basedOn w:val="Normal"/></w:style>
    </w:styles>"""
    paragraphs = []
    for text in BODY.splitlines():
        if not text:
            continue
        pp = '<w:pStyle w:val="Body"/>'
        rp = ""
        if text.startswith("Data "):
            pp += '<w:spacing w:line="240" w:lineRule="auto"/>'
        if wrong and text.startswith("Waktu"):
            pp += '<w:jc w:val="left"/><w:ind w:firstLine="0"/><w:spacing w:line="240"/>'
            rp = '<w:rPr><w:sz w:val="20"/><w:rFonts w:ascii="Arial"/></w:rPr>'
        paragraphs.append(f"<w:p><w:pPr>{pp}</w:pPr><w:r>{rp}<w:t>{text}</w:t></w:r></w:p>")
    doc = f"""<w:document {ns}><w:body>{''.join(paragraphs)}
    <w:sectPr><w:pgSz w:w="11906" w:h="16838"/>
    <w:pgMar w:left="{'1440' if wrong else '2268'}" w:top="1701" w:right="1701" w:bottom="1701"/>
    </w:sectPr></w:body></w:document>"""
    with ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", doc)
        archive.writestr("word/styles.xml", style)


def test_read_only_word_layout_styles_and_overrides(tmp_path):
    path = tmp_path / "template.docx"
    word_fixture(path)
    original = path.read_bytes()
    args = [path, "--kampus", "unsia-ta", "--json"]
    result = json.loads(run(*args, check=True).stdout)
    campus = result["campus"]
    assert campus["formatting"] == "checked" and not campus["issues"]
    assert {"font", "spacing", "abstract_spacing", "lebar (cm)"} <= set(campus["checked_properties"])
    assert path.read_bytes() == original
    word_fixture(path, wrong=True)
    original = path.read_bytes()
    campus = json.loads(run(*args, check=True).stdout)["campus"]
    messages = [i["message"] for i in campus["issues"]]
    for label in ("margin kiri", "font", "ukuran", "spacing", "indentasi", "alignment"):
        assert any(label in m for m in messages)
    result = review_text(BODY, kampus="unsia-tugas", requirements={"margin_cm": {"kiri": 2.54}},
                         docx_path=path)
    assert not result["campus"]["issues"]
    assert path.read_bytes() == original
    assert run(path, "--kampus", "unsia-ta", "--fix", "--write").returncode != 0
    assert path.read_bytes() == original


def test_coursework_does_not_assume_required_bibliography(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text("Saya merefleksikan pengalaman belajar.", encoding="utf8")
    result = run(path, "--kampus", "unsia-tugas", check=True)
    assert "instruksi dosen" in result.stdout
    assert "tidak ditemukan" not in result.stdout and "UNSIA-ABSTRACT" not in result.stdout
    assert "UNSIA-ABSTRACT" in run(path, "--kampus", "unsia-ta", check=True).stdout


def test_unknown_layout_is_reported_as_partial(tmp_path):
    path = tmp_path / "plain.docx"
    xml = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           '<w:body><w:p><w:r><w:t>Data tersedia.</w:t></w:r></w:p></w:body></w:document>')
    with ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", xml)
    campus = json.loads(run(path, "--kampus", "unsia-ta", "--json", check=True).stdout)["campus"]
    assert campus["formatting"] == "partial" and not campus["checked_properties"]
    assert "margin kiri" in str(campus["manual_checks"])
