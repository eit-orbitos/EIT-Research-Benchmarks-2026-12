# EIT Arrhenius 01

**How much can two estimates differ when both read 0.41 eV?**

The five mean currents in the public peer review file give 0.412910448 eV. The five means printed in the article give 0.412417807 eV under the same regression. The second estimate is lower by **0.492641 meV (0.11931%)**. A check that compares only the two displayed energies misses this difference.

This software benchmark tests input selection, the order of rounding and the sign, units and denominator of the comparison. It uses public numerical observations from [Wu et al., Nature Communications (2026)](https://doi.org/10.1038/s41467-026-80354-6). The benchmark is an independent calculation by Toni Mladenovski, EIT Networks LLC. Version 0.1.0, 22 December 2026. Prepared with ChatGPT assistance.

## Run offline

Use Python 3.11 or later. The benchmark uses only the standard library. From this directory run

```sh
python3 -B benchmark.py
python3 -B oracle.py
python3 -B -m unittest -v
```

The first command checks 22 numerical fields and the log comparison. The second verifies the fixed reference with 70-digit decimal arithmetic. The last runs 13 tests including ten intentionally incorrect result variants. For an optional integrity check on systems with GNU Coreutils, run `sha256sum -c SHA256SUMS`.

## Compare a different implementation

Read `inputs.csv`, calculate all five fits and both changes, and write a JSON object with the keys and numeric types in `expected.json`. The following commands demonstrate the interface using the supplied implementation.

```sh
python3 -B benchmark.py --emit > candidate.json
python3 -B benchmark.py --score candidate.json
```

Scoring accepts exactly the 22 finite numbers in the specified nested structure. Exit status zero means that all fields are within absolute tolerance. A failed score names the affected fields. Duplicate keys, extra or missing keys, strings in place of numbers, and files over 64 KiB fail. Reference answers are public. This is a regression test with known answers. A passing submission alone cannot demonstrate how the values were obtained.

| Field | Absolute tolerance |
|---|---:|
| slope_K | 1e-7 K |
| intercept | 1e-9 |
| r2 | 1e-11 |
| energy_eV | 1e-11 eV |
| decrease_meV | 1e-9 meV |
| decrease_percent | 1e-9 percentage points |

## Calculation and reference values

For each series fit a straight line with an intercept and equal weights. Set x = 1/T with T in kelvin, y = ln(I/nA), and E = −kᵦ × slope. The code uses kᵦ = (1.380649 × 10⁻²³)/(1.602176634 × 10⁻¹⁹) eV/K from the [SI defining constants](https://physics.nist.gov/cuu/pdf/all.pdf). The three primary fits keep the transformed coordinates at working precision. The two sensitivity cases round **both** coordinates to five decimal places before fitting, with ties to even. That convention is a controlled experiment. It does not establish which settings the original researchers used.

| Case | Input | Slope (K) | R² | E (eV) |
|---|---|---:|---:|---:|
| review | Published response to reviewers | −4791.626779 | 0.954045 | 0.412910448 |
| article | Printed means near Fig. 5e | −4785.909913 | 0.954366 | 0.412417807 |
| source_mean | Four measurements averaged at each T | −4785.911276 | 0.954366 | 0.412417924 |
| review_5dp | Review with rounded coordinates | −4779.157572 | 0.951667 | 0.411835935 |
| article_5dp | Article with rounded coordinates | −4773.425445 | 0.951980 | 0.411341979 |

The positive decrease in meV is 1000 × (E_review − E_article). The percentage decrease is 100 × (E_review − E_article)/E_review. Compute these from unrounded estimates. Substituting the full workbook means for the printed article values changes the decrease to about 0.11928%. The extra digits are for numerical testing and do not describe experimental precision.

The natural logs of the five printed review means agree with all five Fig. 5f ordinates at the stored decimal places. Neither of the other two series matches any of the five. This comparison uses the stored precision separately for each cell. The 5dp experiment applies a different, uniform precision rule. The agreement alone cannot determine the original workflow.

## What the tests cover

The main calculation uses centered sums with binary floating point. A separate implementation in `oracle.py` computes pairwise differences in decimal arithmetic and converts final answers to JSON numbers. The suite also checks an analytical Arrhenius curve, unit conversion, row reordering, invalid observations, changes to the input file and errors in the results. The reference generation option `oracle.py --generate` replaces the local expected file and is for maintainers only.

All five estimates round to 0.41 eV. The test does not estimate experimental uncertainty, determine a microscopic transport mechanism, reproduce an entire publication or qualify a larger EIT system.

See [SOURCES.md](SOURCES.md) for cell locations, original file digests and attribution, and [LICENSE.md](LICENSE.md) for reuse terms.
