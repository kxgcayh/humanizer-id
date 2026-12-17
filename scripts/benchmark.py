"""Run from a checkout. Measure edits against labeled examples without network access."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_id import __version__, compare_texts, fix_text
from humanizer_id.engine import load_data
from humanizer_id.policy import replacements


def measure():
    data = load_data()
    active = [entry for category in data[0]["kategori"].values()
              for entry in category["entri"] if not entry["pola"].startswith("[telaah]")]
    controls = json.loads((ROOT / "tests/corpus_negative.json").read_text(encoding="utf-8"))["kalimat"]
    result = {
        "version": __version__, "active_examples": len(active), "control_examples": len(controls),
        "enabled_rules": sum(bool(replacements(e)) for e in active),
        "changed_examples": 0, "exact_reference_edits": 0, "review_other_edits": [],
        "unexpected_clean_edits": [], "non_idempotent": [], "marker_changes": [],
    }

    def fix(text):
        return fix_text(text, *data, "akademik")

    def check_clean(key, text):
        if fix(text) != (text, 0, []):
            result["unexpected_clean_edits"].append(key)

    for entry in active:
        key = entry["id"]
        source, reference = entry["contoh_salah"], entry["contoh_benar"]
        check_clean(key, reference)
        edited, _, _ = fix(source)
        if edited == source:
            continue
        result["changed_examples"] += 1
        if edited == reference:
            result["exact_reference_edits"] += 1
        else:
            result["review_other_edits"].append(key)
        if fix(edited) != (edited, 0, []):
            result["non_idempotent"].append(key)
        if compare_texts(source, edited)["needs_review"]:
            result["marker_changes"].append(key)
    for index, text in enumerate(controls):
        check_clean(f"control-{index}", text)
    return result


if __name__ == "__main__":
    results = measure()
    print(json.dumps(results, indent=2))
    if any(results[k] for k in ("unexpected_clean_edits", "non_idempotent", "marker_changes")):
        sys.exit(1)
