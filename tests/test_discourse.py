import json
from pathlib import Path
import subprocess
import sys

from humanizer_id import check_discourse, rhythm
from humanizer_id.engine import audit_text, load_data

TEXT = "\n\n".join("Selain itu, siswa mencatat " + value + "."
                   for value in ("suhu air", "waktu pemanasan", "volume air"))


def test_review_explains_span_and_respects_sections():
    hits = check_discourse(TEXT)
    assert len(hits) == 1
    assert hits[0]["related_lines"] == [1, 3, 5] and hits[0]["action"] == "review"
    assert not check_discourse(TEXT.replace("\n\n", "\n## Bagian\n"))
    assert not check_discourse("- " + TEXT.replace("\n\n", "\n- "))
    assert not check_discourse("“" + TEXT + "”")
    assert not check_discourse("```\n" + TEXT + "\n```")
    assert not check_discourse("Daftar Pustaka\n" + TEXT)


def test_sentence_and_reference_cues():
    assert check_discourse(TEXT.replace("\n\n", " "))[0]["id"] == "WAC-003"
    assert check_discourse("Hal ini menunjukkan hasil awal.")[0]["id"] == "WAC-002"
    assert not check_discourse("Hasilnya tetap.\n\nHal ini menunjukkan kestabilan.")
    line = "Percobaan dilakukan selama lima menit."
    assert check_discourse(line + " " + line)[0]["id"] == "WAC-004"
    assert check_discourse(line + "\n\n" + line)[0]["id"] == "WAC-005"


def test_opt_in_and_descriptive_rhythm():
    data = load_data()
    assert not audit_text(TEXT, *data)
    assert audit_text(TEXT, *data, discourse=True)[0]["id"] == "WAC-001"
    assert rhythm(TEXT)["sentence_words_sd"] == 0
    assert rhythm("Singkat.")["sentence_words_sd"] is None


def test_wacana_json(tmp_path):
    path = tmp_path / "catatan.md"
    path.write_text(TEXT, encoding="utf-8")
    result = subprocess.run([sys.executable, str(Path(__file__).parents[1] / "scripts/audit.py"),
                             str(path), "--cek-wacana", "--score", "--json"],
                            text=True, capture_output=True, check=True)
    payload = json.loads(result.stdout)
    assert payload["rhythm"]["paragraphs"] == 3
    assert payload["findings"][0]["action"] == "review"
    assert payload["score"]["score"] < 100
