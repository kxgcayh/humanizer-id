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

## README artwork and counts

Edit [the banner](../assets/banner-light.svg) and [the comparison](../assets/compare/before-after-light.svg) in their light desktop SVGs. Each uses two equal panels. Run `python -m tools.build_artwork --write` to regenerate the dark and mobile versions. Run the same command without `--write` to check them.

The data builder updates the block between `stats:start` and `stats:end` in the README from the rule, glossary and preset data. Keep counts out of the illustrations. The offline validation and test suite catch stale counts.

## Update and verify

Edit `data/spelling/reviewed.json` or `data/vocabulary/it.json` for fork additions. Keep the original flat JSON locations for existing consumers. The builder replaces the reserved IDE and IDK entries and records with a `pasti_id`. Edit other legacy entries under `data/` before rebuilding.

```sh
python -m tools.build_data --write
python -m tools.validate_references
python -m tools.validate_references --online spelling terms journals
python scripts/benchmark.py
python -m pytest -q tests
```

Offline checks compare packaged data, exercise the builder, reject malformed examples, check spelling conflicts, and reconcile DOIs in reference notes with the journal index. Online checks are optional and can run separately. They query only the selected public catalogues and send no manuscript text. A temporary outage or layout change requires a retry or manual inspection. Do not replace a pinned title solely to silence an error.

The spelling check covers the 18 fork entries. The terminology check looks up the 19 PASTI records and their discipline. Journal verification compares the DOI and title against Crossref, with an explicit publisher check for the unresolved [KIBASP article](https://journal.ipm2kpe.or.id/index.php/KIBASP/article/view/19144). Matching metadata alone cannot prove that an article supports a rule. Many inherited rules still cite a source only in free text.

For additional evaluation see the [licensed corpus](../corpus/README.md). Report changes and review their context before adding a correction.
