"""Extract proposed spelling pairs from a local PDF, text or Markdown. No automatic imports."""
import argparse
import json
from pathlib import Path
import re


def pages(path):
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise SystemExit("PDF input requires the optional pypdf package")
        for page in PdfReader(path).pages:
            yield page.extract_text() or ""
    else:
        yield from path.read_text(encoding="utf-8").split("\f")


def candidates(text, source, page, standard_first=False):
    for number, line in enumerate(text.splitlines(), 1):
        if standard_first:
            fields = [v.strip(" *`") for v in re.split(r"\||\s{2,}|\t", line.strip().strip("|")) if v.strip()]
            if len(fields) < 2 or fields[0].lower() in {"baku", "standard"}:
                continue
            target, original = fields[:2]
        else:
            parts = re.split(r"\s*(?:→|->)\s*", line.strip())
            if len(parts) != 2:
                continue
            original, target = parts
        for original in original.split(", ") if standard_first else [original]:
            if original.casefold() == target.casefold() or not all(
                re.fullmatch(r"[^\W\d_][\w ’'-]{1,49}", value) for value in (original, target)
            ):
                continue
            yield {"original": original, "suggestion": target, "source": source,
                   "page": page, "line": number, "status": "unreviewed"}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    cli.add_argument("--source", required=True, help="Original source URL or DOI")
    cli.add_argument("--page", type=int, help="Only process this PDF page (one-based)")
    cli.add_argument("--standard-first", action="store_true", help="Read standard forms first, separated by | or two spaces")
    args = cli.parse_args()
    for page, content in enumerate(pages(args.path), 1):
        if args.page and page != args.page:
            continue
        for entry in candidates(content, args.source, page, args.standard_first):
            print(json.dumps(entry, ensure_ascii=False))


if __name__ == "__main__":
    main()
