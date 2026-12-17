# Maintaining the Indonesian datasets

Run these commands from the fork root. Catalogue requests return metadata. The ministry download requires a specific record ID and a new destination path. OpenAlex lists available PDF links and license labels. Set `OPENALEX_API_KEY` in the environment if needed. Check the publisher's terms before using an article.

```sh
python -m tools.fetch_books "pilihan kata" --limit 5
python -m tools.fetch_books --id 32802 --download /tmp/mustakim.pdf --output /tmp/mustakim.json
python -m tools.fetch_journals "kesalahan ejaan" --limit 5
python -m tools.extract_rules /tmp/mustakim.pdf --source https://repositori.kemendikdasmen.go.id/32802/ --standard-first --page 78
```

Install `pypdf` in a separate maintainer environment for PDFs. Plain text and Markdown use the standard library. The extractor accepts `variant → standard` lines or standard-first two-column tables. Check each candidate against the original page. Scanned PDFs require prior OCR. An empty result does not establish that a source lacks rules.

Keep downloaded materials outside the repository. Record the title, edition, URL, printed page, PDF page, rights information, and any source digest for reviewed rules. New candidates stay unreviewed until an editor checks context, confirms spelling, adds a clean counterexample, and runs the regression suite.
