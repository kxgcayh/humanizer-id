"""Validate bundled data offline. Opt in to refreshing source evidence."""
import argparse
from html import unescape
import json
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor

from .build_data import ROOT, DATA, build, read
from .sources import fetch
from humanizer_id.policy import replacements

REFS = ROOT / "references"
EYD = "https://ejaan.kemendikdasmen.go.id/eyd/penulisan-kata/kata-turunan/"
KBBI = "https://kbbi.kemendikdasmen.go.id/entri/"
PASTI = "https://pasti.kemendikdasmen.go.id/"
PUBLISHER = {
    "10.31539/6gwka618": ("https://journal.ipm2kpe.or.id/index.php/KIBASP/article/view/19144",
                        "Kesalahan Berbahasa Indonesia dalam Abstrak Skripsi Mahasiswa Pendidikan Bahasa dan Sastra Indonesia Universitas Muhammadiyah Bengkulu Tahun 2024"),
}
DOI = re.compile(r"\b10\.\d{4,9}/[A-Za-z0-9./_()-]+")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_rules(data):
    entries = [entry for cat in data["kategori"].values() for entry in cat["entri"]]
    require(len(entries) == data["total_entri"] == data["metadata"]["total_entri"], "Rule count mismatch")
    for key in ("id", "pola"):
        require(len({e[key].strip().casefold() for e in entries}) == len(entries), f"Duplicate {key}")
    pairs = {}
    for e in entries:
        key = e["id"]
        for field in ("id", "pola", "penjelasan", "contoh_benar", "contoh_salah"):
            require(e[field].strip(), f"{key}: missing {field}")
        require(e["contoh_benar"].strip() != e["contoh_salah"].strip(), f"{key}: identical examples")
        require(not re.search(r"""\[['"]""", e["contoh_benar"]), f"{key}: malformed example")
        require(e["saran_pengganti"], f"{key}: no suggestion")
        for source, target in replacements(e).items():
            require(source != target.casefold(), f"{key}: no-op correction")
            require(pairs.setdefault(source, target) == target, f"{key}: ambiguous correction")
    require(not {t.casefold() for t in pairs.values()}.intersection(pairs), "Chained corrections")
    return {"rules": len(entries), "reviewed_pairs": len(pairs),
            "rules_with_rujukan": sum(bool(e.get("rujukan")) for e in entries),
            "manual": sum(e["pola"].startswith("[telaah]") for e in entries)}


def journal_index():
    return json.loads((REFS / "journals" / "crossref.json").read_text(encoding="utf-8"))


def offline():
    for path in DATA.glob("*.json"):
        other = ROOT / "humanizer_id" / "data" / path.name
        require(other.read_bytes() == path.read_bytes(), f"Packaged copy differs: {path.name}")
    stats = check_rules(read("kalke-indonesia.json"))
    build()
    terms = 0
    for domain in read("glosarium-lintas-bidang.json")["bidang"].values():
        seen = set()
        for item in domain["istilah"]:
            term = item["asing"].strip().casefold()
            require(term and term not in seen and item["baku"].strip(), f"Invalid glossary entry: {term}")
            seen.add(term)
            terms += 1
    ids = [row[2] for row in read("vocabulary/it.json")]
    require(len(set(ids)) == len(ids) and all(isinstance(i, int) and i > 0 for i in ids), "Invalid PASTI IDs")
    for key, source, _, new, _ in read("spelling/reviewed.json"):
        require(source in {"eyd-turunan", f"kbbi-{new}"}, f"{key}: unknown source")
    notes = list(REFS.rglob("*.md"))
    dois = {token.rstrip(".)").lower() for note in notes for token in DOI.findall(note.read_text(encoding="utf8"))}
    index = {**journal_index(), **{doi: title for doi, (_, title) in PUBLISHER.items()}}
    require(dois == set(index), f"DOI index differs: {sorted(dois.symmetric_difference(index))}")
    require(all(title.strip() for title in index.values()), "Missing journal title")
    return {**stats, "terms": terms, "pasti_ids": len(ids), "reference_notes": len(notes), "dois": len(dois)}


def plain(fragment):
    return " ".join(unescape(re.sub(r"<[^>]+>", "", fragment)).casefold().split())


def verify_spelling():
    evidence = {}
    eyd = fetch(EYD).decode()
    examples = {plain(s) for s in re.findall(r"<li>(.*?)</li>", eyd, re.S)}
    for key, source, old, new, _ in read("spelling/reviewed.json"):
        if source == "eyd-turunan":
            require(new in examples, f"{key}: form not found on EYD page")
        else:
            if new not in evidence:
                time.sleep(.5)
                text = fetch(KBBI + new).decode()
                evidence[new] = plain(" ".join(re.findall("<h2.*?</h2>", text, re.S)))
            heading = evidence[new]
            require(new in heading.replace(".", "") and re.search(rf"\b{re.escape(old)}\b", heading),
                    f"{key}: check KBBI evidence manually")
    return len(read("spelling/reviewed.json"))


def verify_terms():
    # The site keeps the selected record in a session. Never persist the cookie.
    session = build_opener(HTTPCookieProcessor())
    for term, expected, key in read("vocabulary/it.json"):
        params = urlencode(dict(id=key, fasing=term, pilih=1, ran=0, page=1))
        with session.open(PASTI + "istilah_resultdet1.php?" + params, timeout=20) as response:
            response.read(200_000)
        with session.open(PASTI + "istilah_resultdetail1.php", timeout=20) as response:
            text = plain(response.read(400_000).decode())
        match = re.search(r"bentuk asing\s*:\s*(.*?)\s*padanan dalam bahasa indonesia\s*:\s*(.*?)\s*ranah\s*:\s*teknologi informasi", text)
        require(match and match[1] == term and expected in re.split(r";\s*", match[2]), f"Check PASTI {key}")
        time.sleep(.65)
    return len(read("vocabulary/it.json"))


def verify_journals():
    for doi, title in journal_index().items():
        record = json.loads(fetch("https://api.crossref.org/works/" + doi))["message"]
        require(record["DOI"].lower() == doi and plain(title) == plain(record["title"][0]), f"Check DOI {doi}")
        time.sleep(.6)
    for doi, (url, title) in PUBLISHER.items():
        html = fetch(url).decode()
        heading = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
        require(heading and plain(title) in plain(heading[1]) and doi in html.lower(),
                f"Publisher evidence missing for {doi}")
    return {"crossref": len(journal_index()), "publisher": len(PUBLISHER)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    checks = {"spelling": verify_spelling, "terms": verify_terms, "journals": verify_journals}
    cli.add_argument("--online", nargs="+", choices=checks, default=[])
    args = cli.parse_args()
    try:
        report = offline()
        for group in args.online:
            report["checked_" + group] = checks[group]()
        print(json.dumps(report, indent=2))
    except (ValueError, OSError, KeyError, IndexError, TypeError) as error:
        sys.exit(f"Verification failed: {error}")
