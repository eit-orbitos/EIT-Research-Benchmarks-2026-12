# Sources and data preparation

J. Wu, Y. Liu, Z. Liu et al. (2026). *Mechanically driven proton pump via carbon dots linked egg white hydrogel for piezo-protonic device*. Nature Communications. [Article, peer review file and source data](https://www.nature.com/articles/s41467-026-80354-6). [Article DOI](https://doi.org/10.1038/s41467-026-80354-6).

The article DOI identifies the source study. The study authors did not prepare this independent benchmark. No endorsement is implied. The release includes numerical facts, calculated means and original analysis code. It excludes the original workbook, PDFs, illustrations and correspondence.

## Rebuild the input columns

Read rows in order of increasing temperature. Each row of the CSV uses one temperature.

| CSV field | Origin and transformation |
|---|---|
| temp_K | Source Data, Fig.5e, B2 through F2 in kelvin |
| review_nA | Peer Review File, PDF pages 27 and 42, Figs. R15 and R5. Transcribe the five printed means once. The two occurrences repeat the same values. |
| article_nA | Reference article PDF page 7, paragraph describing Fig. 5e. Keep the displayed precision of each number. |
| source_mean_nA | Source Data, Fig.5e, B4 through F7. Calculate the arithmetic mean down each column from four currents before taking any logarithm. |
| fig5f_ln | Source Data, Fig.5f, B2 through B6. Preserve the decimal precision of each numeric token for the comparison. |

The reported currents are in nA. The input contains five paired conditions. The analysis does not treat the two series as independent experiments. Verify that the five calculated means round to the printed article values and that Fig.5f A2 through A6 equal 1/T rounded to five decimal places. Use the temperatures themselves for the primary fits. All regressions in this release are recalculated.

## SHA-256 of the source versions checked

| Source | Digest |
|---|---|
| Publisher reference PDF | `154fcaa16471dbd4723b55db32e2a330c7a1e8e815d893757d05272cb74b3338` |
| 41467_2026_80354_MOESM2_ESM.pdf | `ebacd77e7880fb3d999fb42b65ed9e868014e41dcb017f50fb8a576ddfdd72b8` |
| 41467_2026_80354_MOESM3_ESM.xlsx | `1515cf42ba4683362dc61e6e3d8bae2d8c5d4ab883b15d89a53226af3f9e300d` |

The publisher may update files. A mismatch calls for checking the version and cell locations before reusing these references. The published peer review file carries [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The article states [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). See each original file for credit lines. The listed numbers were transcribed, reordered by temperature or averaged as indicated above.
