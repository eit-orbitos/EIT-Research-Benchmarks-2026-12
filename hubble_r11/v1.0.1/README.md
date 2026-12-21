# Hubble paired-source angular separation benchmark · EIT R11

**Version 1.0.1 · Toni Mladenovski and Mihail Mladenski · 21 December 2026**

Use this offline benchmark to measure **separation, position and assignment** on the same 28 pairs. Every position is matched by Hubble Source Catalog v3 MatchID. A pair belongs to one image group and one filter. A pair here does not imply a binary system.

[How to interpret the scores](README_BENCHMARK.md) · [Inputs and outputs](USAGE.md) · [Citation](CITATION.cff)

Version 1.0.1 updates the author list and adds post-reveal diagnostics for reference caps and directions. All six original input and scoring files (the three CSVs, PROTOCOL.md, score_pairs.py and inference.py) are unchanged. The version number in the protocol identifies the original experiment.

Open **EIT_R11_Hubble.html** locally to explore the fields. Pick a field or search by MatchID. Choose R10 or R11, then press Swap to exchange its predictions. The map uses an azimuthal equidistant projection centered on the reference mean, with north up and east left. Scores use spherical distances.

## Quick start

Python 3.9 or later is sufficient for the core benchmark. Run inside the unpacked folder.

```sh
python3 -B -m unittest -v test_score_pairs test_diagnostics
python3 -B validate.py
python3 -B score_pairs.py predictions.csv truth.csv --out results.json
python3 -B diagnostics.py --out directions.csv
```

To evaluate another predictor, supply one row per target with columns target,RA_deg,Dec_deg in a separate CSV. See [USAGE.md](USAGE.md). The optional command `python3 -B inference.py` reproduces the field bootstrap and sign-flip tests using NumPy (tested with 2.3.5). No login or network access is required.

The [frozen predictions](https://github.com/eit-orbitos/EIT-Research-Benchmarks-2026-12/commit/37d087f9c2e31dd4fdd7bb3f9d9e69c5a694f0d3) and the digest of the [protocol](PROTOCOL.md) were committed before the held-out target lookups. The source data already existed. The test labels are now available, so a model tuned on this file requires a new evaluation sample.

## What changed

Take four reference directions per group. Their normalized vector sum defines the anchor mean. R11 takes the median of the six pairwise angular spacings among the references. It preserves the midpoint and signed direction of the two R10 forecasts in the tangent plane at the mean. A scalar bisection makes the spherical separation equal to that median. The supplied R10 vectors are fixed baseline inputs. The release reconstructs R11 from those vectors and the anchors. It does not train R10.

| Same 28 fields | Mean absolute separation error | Mean position error | Assignment wins |
|---|---:|---:|---:|
| R11 | 104.57″ | 122.68″ | 15/28 |
| R10 | 138.68″ | 114.18″ | 16/28 |
| Four-anchor mean | 169.93″ | 112.61″ | 28 ties |

R11 reduced mean absolute separation error by 34.11″ (24.59%, paired 95% bootstrap interval 5.73″ to 70.21″ for the reduction). It was closer in 18 of 28 fields. Omitting any one field yielded mean reductions from 21.10″ to 38.09″. The mean position error increased by 8.50″ relative to R10. The R11 assignment statistic was +4.57″ per source with one-sided randomization p = 0.30048. There is no clear evidence of individual assignment ability. The common anchor mean had the smallest mean position error.

## Data and limitations

- predictions.csv holds 56 frozen forecasts. anchors.csv contains the 112 references. truth.csv gives HSC v3 summary MagAper2 catalog coordinates, observation ranges and query URLs. Use the version in each URL. Treat MatchID as a catalog identifier, never as a physical distance or ordering. Catalog positions are in degrees, with no propagation to a new epoch.
- All IDs are fresh relative to earlier panels, while the 28 image groups were used before. The Hubble Catalog of Variables flags these as high-confidence variable sources. Stellar classification, physical identity across catalogs, and independence between groups are not guaranteed.
- Two groups (1017300 and 1037445) had a source less than 1″ from an earlier comparison position. Both are retained. Omitting those groups as a sensitivity check gave 39.26″ lower mean separation error. The earlier panels are unnecessary for evaluating this release.
- This small benchmark assesses held-out catalog positions under one sampling rule. It is unsuitable as an astrometric calibration, an identification service or evidence of an underlying physical model.

## Provenance and reuse

Based on public NASA/ESA Hubble Space Telescope catalog data obtained from the Mikulski Archive for Space Telescopes (MAST) at the Space Telescope Science Institute (STScI). See [HSC fields](https://catalogs.mast.stsci.edu/hsc/summary-fields.html), [HCV fields](https://catalogs.mast.stsci.edu/hsc/hcv-summary-fields.html), [catalog API](https://catalogs.mast.stsci.edu/docs/hsc.html) and [Bonanos et al. 2019](https://doi.org/10.1051/0004-6361/201936026). This is an independent benchmark. No institutional review or endorsement is claimed.

Please cite both authors as listed in CITATION.cff. AI assistance was used for implementation, testing and drafting. The repository's existing terms apply to EIT-authored software and documentation. See LICENSES.md for links. Original catalog data retain their source terms.
