"""Search Indonesian education ministry publications or request an EPrints record by ID."""
import hashlib
import json
from html import unescape
from pathlib import Path
import re
from urllib.parse import quote, urlencode

from .sources import fetch, parser, run

ROOT = "https://repositori.kemendikdasmen.go.id"


def search(query, limit):
    url = ROOT + "/cgi/search/simple?" + urlencode({"q": query, "_action_search": "Search"})
    page = fetch(url).decode()
    links = re.findall(r'<a href="https?://repositori\.kemendikdasmen\.go\.id/(\d+)/">(.+?)</a>', page, re.S)
    if not links and "Search results" not in page:
        raise ValueError("Unexpected EPrints search page")
    results = {}
    for key, label in links:
        title = unescape(re.sub("<[^>]+>", "", label)).strip()
        if title:
            results[key] = {"id": int(key), "title": title, "url": f"{ROOT}/{key}/"}
    return list(results.values())[:limit]


def record(key, download=None):
    if key < 1:
        raise ValueError("Expected a positive record ID")
    raw = json.loads(fetch(f"{ROOT}/cgi/export/eprint/{key}/JSON/repositori-eprint-{key}.js"))
    if int(raw["eprintid"]) != key:
        raise ValueError("Record ID mismatch")
    result = {"id": key, "title": raw["title"], "year": raw.get("date"),
              "url": f"{ROOT}/{key}/", "authors": [a["name"] for a in raw.get("creators", [])]}
    for doc in raw.get("documents", []):
        if doc.get("security") != "public" or doc.get("mime_type") != "application/pdf":
            continue
        result["pdf"] = f"{ROOT}/{key}/{int(doc['pos'])}/" + quote(doc["main"], safe="")
        result["rights"] = doc.get("copyright")
        break
    if download:
        if not result.get("pdf"):
            raise ValueError("No public PDF listed")
        pdf = fetch(result["pdf"], limit=50_000_000)
        if not pdf.startswith(b"%PDF-") or b"%%EOF" not in pdf[-2048:]:
            raise ValueError("Invalid or incomplete PDF")
        with download.open("xb") as out:
            out.write(pdf)
        result["sha256"] = hashlib.sha256(pdf).hexdigest()
    return result


def resolve(args):
    if args.id is not None and not args.query:
        return record(args.id, args.download)
    if args.query and args.id is None and not args.download:
        return search(args.query, args.limit)
    raise ValueError("Use a query or --id NUMBER [--download NEW.pdf]")


if __name__ == "__main__":
    cli = parser(__doc__)
    cli.add_argument("--id", type=int)
    cli.add_argument("--download", type=Path)
    run(cli, resolve)
