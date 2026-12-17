"""Fetch pinned licensed samples on request and measure editor behavior locally."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter

from humanizer_id import compare_texts, fix_text
from humanizer_id.engine import load_data
from .sources import fetch

ROOT = Path(__file__).resolve().parents[1] / "corpus"


def sources():
    return json.loads((ROOT / "sources.json").read_text(encoding="utf8"))


def verified_file(path, url, digest, download=False):
    existing = path.is_file()
    if existing or not download:
        raw = path.read_bytes()
    else:
        raw = fetch(url)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch: {path.name}")
    if not existing:
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as handle:
            handle.write(raw)
    return raw.decode("utf-8")


def records(source, download=False):
    name = source["name"]
    base = f"https://raw.githubusercontent.com/UniversalDependencies/UD_Indonesian-{name}/{source['revision']}"
    entries = {}
    for filename, digest in source["files"].items():
        if Path(filename).name != filename or name not in {"GSD", "CSUI"}:
            raise ValueError("Invalid corpus path")
        text = verified_file(ROOT / "local" / name / filename, f"{base}/{filename}", digest, download)
        if filename.endswith(".conllu"):
            for block in text.strip().split("\n\n"):
                meta = dict(line[2:].split(" = ", 1) for line in block.splitlines()
                            if line.startswith("# ") and " = " in line)
                if not meta.get("text") or meta["sent_id"] in entries:
                    raise ValueError("Invalid sentence record")
                entries[meta["sent_id"]] = meta["text"]
    if len(entries) != source["records"]:
        raise ValueError(f"Unexpected corpus size for {name}")
    return entries


def controls(data):
    count = 0
    for path in sorted(ROOT.glob("*/cases.json")):
        for index, (source, expected) in enumerate(json.loads(path.read_text(encoding="utf8")), 1):
            result = fix_text(source, *data)[0]
            if result != expected or fix_text(result, *data)[1] or compare_texts(source, result)["needs_review"]:
                raise ValueError(f"Failed control {path.parent.name}/{index}")
            count += 1
    return count


def measure(data, entries):
    edits = Counter()
    repeated, markers, changed = [], [], []
    for key, text in entries.items():
        result, count, log = fix_text(text, *data)
        if count:
            changed.append(key)
            edits.update(row["id"] for row in log)
            if fix_text(result, *data)[1]:
                repeated.append(key)
            if compare_texts(text, result)["needs_review"]:
                markers.append(key)
    return {"records": len(entries), "changed": changed, "edits": edits,
            "second_pass_changes": repeated, "marker_changes": markers}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true", help="Fetch missing pinned files into corpus/local")
    args = cli.parse_args()
    data = load_data()
    report = {source["name"]: measure(data, records(source, args.download)) for source in sources()}
    print(json.dumps({"controls": controls(data), **report}, indent=2))
    if any(r["second_pass_changes"] or r["marker_changes"] for r in report.values()):
        raise SystemExit(1)
