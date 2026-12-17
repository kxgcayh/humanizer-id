"""Bounded requests and output for public catalogues."""
import argparse
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def fetch(url, *, limit=4_000_000, body=None):
    req = Request(url, data=body, headers={"User-Agent": "humanizer-id/3 (+https://github.com/kxgcayh/humanizer-id)"})
    try:
        with urlopen(req, timeout=25) as response:
            raw = response.read(limit + 1)
    except HTTPError as exc:
        raise ValueError(f"Source returned HTTP {exc.code}. Check availability and request limits.") from None
    except URLError as exc:
        raise ValueError(f"Source unavailable: {exc.reason}") from None
    if len(raw) > limit:
        raise ValueError("Response exceeds size limit")
    return raw


def parser(description):
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("query", nargs="?")
    cli.add_argument("--limit", type=int, default=5, choices=range(1, 21), metavar="1..20")
    cli.add_argument("--output", type=Path, help="Create a new JSON file instead of printing")
    return cli


def run(cli, resolve):
    args = cli.parse_args()
    try:
        payload = json.dumps(resolve(args), ensure_ascii=False, indent=2)
        if args.output:
            with args.output.open("x", encoding="utf-8") as out:
                print(payload, file=out)
        else:
            print(payload)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Catalogue error: {exc}")
