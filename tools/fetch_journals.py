"""Find journal articles and open-access links via OpenAlex. No article text is stored."""
import json
import os
from urllib.parse import urlencode

from .sources import fetch, parser, run


def resolve(args):
    if not args.query:
        raise ValueError("Supply search terms")
    params = {"search": args.query, "per_page": args.limit, "filter": "type:article",
              "select": "id,doi,title,publication_year,best_oa_location"}
    if os.getenv("OPENALEX_API_KEY"):
        params["api_key"] = os.environ["OPENALEX_API_KEY"]
    data = json.loads(fetch("https://api.openalex.org/works?" + urlencode(params)))
    records = []
    for item in data["results"]:
        location = item.get("best_oa_location") or {}
        records.append({"id": item["id"], "doi": item.get("doi"), "title": item["title"],
                        "year": item["publication_year"], "license": location.get("license"),
                        "pdf": location.get("pdf_url")})
    return records


if __name__ == "__main__":
    run(parser(__doc__), resolve)
