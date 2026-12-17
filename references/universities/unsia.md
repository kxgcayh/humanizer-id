# Universitas Siber Asia

The three UNSIA presets serve different documents. Select `unsia` for academic prose, `unsia-tugas` for coursework including UTS and UAS, or `unsia-ta` for the Tugas Akhir report. `uns` continues to mean Universitas Sebelas Maret.

The final-project defaults come from the April 2024 *Pedoman Teknis Penulisan Tugas Akhir*, chapters III and IV, available as a [third-party copy posted by Unsia Safebox](https://fliphtml5.com/zaajb/jvgm/Pedoman_Penulisan_Tugas_Akhir_%28Validasi%29/). Check current program and lecturer instructions before submission. We did not verify a newer edition or a separate PJJ Sistem Informasi handbook. General and coursework profiles are editorial settings created for this fork.

## Using the presets

```sh
python scripts/audit.py article.md --kampus unsia
python scripts/audit.py reflection.md --kampus unsia-tugas --citation-style author-year
python scripts/audit.py report.docx --kampus unsia-ta --profile academic --report
python scripts/audit.py report.docx --kampus unsia-ta --json
```

```python
from humanizer_id import review_text

result = review_text("Data diukur setiap hari [1].", kampus="unsia-ta")
assert result["citations"]["missing_in_bibliography"] == ["[1]"]
```

`--kampus` defaults to the academic domain for these three identifiers. All three check terminology, italics, punctuation and references. General and final-project reviews flag personal pronouns for editorial review. Coursework allows a personal voice and does not require a thesis structure, specific margins or numeric citations by default.

## Per-document instructions

Pass `--requirements instructions.json` with an UNSIA preset to change the checks for a single file. Explicit `--citation-style` wins over JSON, which wins over the campus defaults. For example, a lecturer might request the following settings.

```json
{
  "citation_style": "author-year",
  "formal": false,
  "font": "Arial",
  "font_pt": 11,
  "spacing": 1.5,
  "margin_cm": {"atas": 2.5, "bawah": 2.5, "kiri": 3, "kanan": 2.5}
}
```

Other supported keys are `require_abstracts` (boolean), `abstract_spacing`, `indent_cm`, `alignment` (`both` for justified, `left`, `center` or `right`), and `paper` (`A4`). A partial margin object changes only the named sides. For a different template start with `unsia-tugas` and supply only the properties to check.

## Scope and limitations

| Handbook section | What the checker reviews |
|---|---|
| 3.1 | Separate Abstrak and Abstract headings, one paragraph per language, up to 200 words per abstract, no citations or figure/table references, and one to five alphabetized keywords per language. |
| 4.1–4.3 | A4, 4 cm left margin and 3 cm elsewhere. Times New Roman 12 pt, justified text, 1.5 line spacing, 1.5 cm first-line indent and single-spaced abstracts. |
| 4.4–4.5 | Personal pronouns, standard Indonesian usage, foreign terms and italic suggestions. |
| 4.6 | IEEE numbers in square brackets, first use in sequence, ordered bibliography, duplicates, missing and uncited entries. |

Write the headings `Abstrak` and `Abstract` on separate lines, with `Kata kunci:` and `Keywords:` followed by comma- or semicolon-separated terms. Separate Markdown paragraphs with blank lines. Numeric citation detection handles repeated numbers and ranges such as `[1]–[3]` and `[1, 3-5]`. Use actual bracketed text in the bibliography. Word-generated list labels and unexpanded TeX commands may be unavailable in extracted text. `author-year` checks reference matching, not full APA compliance.

The JSON `campus` object separates `issues` and `manual_checks` from lexical findings. DOCX inspection reads section settings, paragraph styles, inherited styles, and run properties. Review missing settings, theme fonts, front matter and unusual layouts manually. Formatting status describes the availability of evidence. Check the issues even when the status is `checked`. Text and Markdown have no physical layout metadata.

Inspect the rendered document for the 10–30 page range, both abstracts fitting on one page, title and page number placement, and captions above tables and below figures. Confirm the current similarity requirement independently. The 2024 guide mentions a maximum of 30% Turnitin similarity after the defense. The checker cannot calculate that result, determine authorship or certify submission readiness.
