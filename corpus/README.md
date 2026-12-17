# Indonesian evaluation corpus

Run `python -m tools.corpus --download` once. Run `python -m tools.corpus` offline afterward. Checksums in `sources.json` pin the unchanged Universal Dependencies release 2.19 test files together with their attribution and license notices. The tool reads sentence text in memory and reports IDs for review. It refuses to replace modified files.

| Source | Material | Sentences |
|---|---|---:|
| [Indonesian GSD](https://github.com/UniversalDependencies/UD_Indonesian-GSD/tree/50630b97c8c87b39747a5920f3e75d5e067b6997) | News and blog writing | 557 |
| [Indonesian CSUI](https://github.com/UniversalDependencies/UD_Indonesian-CSUI/tree/9ef97815ff9a5f1a3434678ad0f0770602d46856) | Nonfiction and economic news | 374 |

The downloaded materials in `local/` retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See each downloaded README for contributors and provenance. The files remain outside Git and the Python distribution. These sentences have linguistic annotations. They have no gold standard for copyediting, so manually inspect changed IDs before judging accuracy.

The 18 pairs in `academic/`, `professional/` and `general/` are synthetic regression cases written for this fork under its MIT license. They are separate from the two published collections. Each pair gives the input and the expected text after one pass.
