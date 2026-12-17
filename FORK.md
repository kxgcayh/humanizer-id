# Humanizer ID 3.x

The [kxgcayh fork](https://github.com/kxgcayh/humanizer-id) builds on [apissaj/humanizer-id](https://github.com/apissaj/humanizer-id/tree/e4807d92af209adf0d074005905dc6fa831ec3e2). Run the examples from this checkout with Python 3.10 or later. The checker uses the standard library and processes drafts locally.

## Review a draft

```sh
python scripts/audit.py draft.md --profile academic --report
python scripts/audit.py draft.md --fix --diff
python scripts/audit.py revised.md --profile academic --compare draft.md --json
```

The first command creates a numbered Markdown report under `humanizer/`. The second previews reviewed spelling and grammar corrections. The third compares a revision with its original. Only `--fix --write` replaces the input, and only for plain text. Keep an original copy. DOCX and LaTeX support is limited to extracted text.

| Profile | Default preset | Additional checks |
|---|---|---|
| `proofread` | `umum` | Punctuation |
| `academic` | `akademik` | Citations, italics, punctuation, discourse and readiness |
| `essay` | `jurnalistik` | Discourse |
| `business` | `dinas` | Discourse and punctuation |

Every profile runs the lexical audit. Override the domain with `--preset`. Use `--cek-wacana` on its own for paragraph and sentence review. A sequence of three repeated openings prompts review. The checker also flags duplicated text and possible references to missing context. Sentence length statistics carry no target. Check deliberate repetition yourself.

## Interpret the results

- `autofix` marks a candidate for the reviewed replacement list. Check the actual preview. `suggest` offers wording options and `review` calls for human judgment. Manual-only `[telaah]` entries stay outside the automatic scanner.
- The checker skips many quoted passages, Markdown code and links, block quotes and bibliography sections. Single-quoted terms remain visible for review. Malformed markup, proper names, validated questionnaires and legal text require manual protection.
- The comparison checks ordered lists of quantities and common units, negations, modality words, citations, quotations and links. A changed marker calls for review. Matching markers cannot establish equivalent meaning or correct attribution.
- The readiness score starts at 100 for nonempty prose. Language, long sentence and formatting deductions scale by word count with a minimum denominator of 100 words. Each unresolved author-year citation costs 16 points and requires review. Each uncited reference costs 2 points and mixed `dkk.` and `et al.` cost 3. The checker cannot verify that a source exists or supports a claim.
- `--only` and `--top` limit the displayed lexical and discourse findings. Scoring uses the full set. JSON schema 1 keeps citation, italic, punctuation, rhythm and comparison details separate from `findings`. Human-readable status messages go to stderr.

## Python API

```python
from humanizer_id import review_text

review = review_text("Menurut Sari (2024), hasilnya stabil.", profile="academic")
assert review["score"]["missing_citations"] == ["Sari (2024)"]
```

Pass `original=` with the original text to compare drafts. Use `compare_texts(original, revision)` for a standalone comparison.

## Reproduce the checks

```sh
python -m pytest -q tests
python scripts/benchmark.py
```

The 3.0.0 benchmark checks 964 active rule examples individually. The reviewed list changed 100 examples, with 94 exact matches to the supplied corrections. Six received partial edits that leave other choices to an editor. All 964 reference corrections and 36 clean controls stayed unchanged. A second pass made no further changes. These are regression checks on the bundled examples. They do not measure performance on unseen writing or predict authorship.

See the [maintainer guide](tools/README.md) for book and journal discovery and rule extraction.
