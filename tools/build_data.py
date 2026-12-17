"""Merge reviewed fork additions into the two flat datasets used by existing clients."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def read(path):
    return json.loads((DATA / path).read_text(encoding="utf-8"))


def spelling():
    data = read("kalke-indonesia.json")
    category = data["kategori"]["kata_baku_dan_morfologi"]
    entries = [e for e in category["entri"] if not e["id"].startswith(("IDK-", "IDE-"))]
    for key, source, old, new, example in read("spelling/reviewed.json"):
        if example.count("{word}") != 1 or old == new:
            raise ValueError(f"Invalid pair {key}")
        entries.append({
            "id": key, "pola": old, "saran_pengganti": [new], "rujukan": source,
            "penjelasan": f"Bentuk baku dalam bahasa Indonesia ialah {new} ({source}).",
            "contoh_salah": example.format(word=old), "contoh_benar": example.format(word=new),
        })
    category["entri"] = entries
    keys = [entry["id"] for cat in data["kategori"].values() for entry in cat["entri"]]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate rule ID")
    data["total_entri"] = data["metadata"]["total_entri"] = len(keys)
    return data


def glossary():
    data = read("glosarium-lintas-bidang.json")
    tech = data["bidang"]["teknologi_dan_rekayasa"]
    terms = [item for item in tech["istilah"] if "pasti_id" not in item]
    seen = {item["asing"].casefold() for item in terms}
    for term, equivalent, key in read("vocabulary/it.json"):
        if term.casefold() in seen or term.casefold() == equivalent.casefold():
            raise ValueError(f"Duplicate or redundant term: {term}")
        seen.add(term.casefold())
        terms.append({"asing": term, "baku": equivalent, "pasti_id": key,
                      "catatan": f"PASTI, Teknologi Informasi, {key}. Periksa konteks teknis sebelum mengganti istilah."})
    tech["istilah"] = terms
    return data


def build(check=True):
    datasets = {"kalke-indonesia.json": spelling(), "glosarium-lintas-bidang.json": glossary()}
    stale = []
    for filename, data in datasets.items():
        raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
        for directory in [DATA, ROOT / "humanizer_id/data"]:
            path = directory / filename
            if not path.exists() or raw != path.read_bytes():
                if check:
                    stale.append(str(path))
                else:
                    path.write_bytes(raw)
    if stale:
        raise ValueError(f"Rebuild with python -m tools.build_data --write: {stale}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    build(check=not cli.parse_args().write)
