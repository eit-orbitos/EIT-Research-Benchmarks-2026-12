# Evaluating predictions for pairs of Hubble catalog sources

**Toni Mladenovski and Mihail Mladenski · EIT R11 v1.0.1**

A pair of predicted positions can have the correct separation even if the two labels are reversed. This benchmark reports three quantities separately so that a researcher can see which part of a proposed method improved.

| Question | Calculation | Unit of comparison |
|---|---|---|
| Does the method recover the spacing? | Absolute difference of predicted and catalog angular separations | One error per field |
| Does it locate each source? | Great-circle distance from each forecast to its catalog position | Two errors per field |
| Does the assigned order help? | Mean error after swapping the forecasts minus the assigned mean error | One signed gain per field |

Positive swap gain favors the supplied order. Zero indicates a tie. Inference uses image groups, preserving both targets in each group. For the secondary test, fieldwise sign changes correspond to exchanging the labels under the conditional exchangeability assumption. Its one-sided p value concerns the mean signed gain. It does not test a change relative to the reference mean.

## Try another predictor

1. Work from the anchor coordinates and the input features available to the method. Exclude the target coordinates, positional lookup URLs and results during fitting. Treat the two targets as one evaluation unit.
2. Write a CSV with exactly three columns named `target,RA_deg,Dec_deg`. Include each of the 56 target identifiers once. Save a digest before scoring. Public labels permit reproducible development. Use fresh fields and a separate commitment for a new blind evaluation.
3. Run the following from an unpacked release. Choose a fresh output path on each run.

```sh
python3 -B score_pairs.py predictions.csv truth.csv --candidate my_model.csv --out scores.json
python3 -B diagnostics.py --candidate my_model.csv --out directions.csv
```

See [USAGE.md](USAGE.md) for the scorer and [PROTOCOL.md](PROTOCOL.md) for the original comparison. The viewer shows the frozen methods only.

## Reference caps and directions

These additional summaries were designed after revealing the 56 catalog positions. They leave all forecasts and original endpoints unchanged. Use them to examine errors retrospectively.

Let c be the normalized sum of the four reference directions. Define the spherical cap radius r as the greatest reference distance from c. References were chosen by the protocol within a group and filter. They need not be the four closest neighbors. Let b be the target distance from c, and h the forecast distance from c.

**Boundary.** For any forecast limited to this cap, the smallest attainable error for that target is max(0, b − r). This follows from the triangle inequality and is achieved on the arc toward the target. The target may be outside the cap and a forecast inside it can still improve on c. In the R11 panel 20 of 56 targets are outside, across 14 of 28 fields. Both R10 and R11 stay inside for all 56 forecasts. The mean lower bound on error under this constraint is 37.10 arcseconds. This sample does not estimate a catalog-wide rate.

**Direction.** For b and h strictly between zero and π, let φ be the angle at c between the bearings toward the target and the forecast. With distances in radians the spherical cosine rule gives an exact condition for improvement.

$$
\cos\varphi > \cot b\,\tan(h/2).
$$

The angle depends on the catalog position. A system predicting an unknown position cannot use this condition directly to choose a step. At the center, or where the bearing is undefined, the diagnostic reports no bearing. The error comparison remains available.

| After revealing the targets | Better than c | Nonpositive directional cosine | Positive cosine without improvement |
|---|---:|---:|---:|
| R11 | 20 | 25 | 11 |
| R10 | 25 | 26 | 5 |

All entries in these two rows have a defined bearing. The shared reference mean ties by construction. Diagnostic distances are in arcseconds and angles in degrees where indicated. The diagnostic uses a numerical tolerance of one millionth of an arcsecond. This tolerance concerns numerical comparisons only. In the exported table, pair statistics repeat for both members. Select role T1 before counting pairs.

## Limits of interpretation

The underlying HSC catalog serves as the positional reference. The files contain no independent labels for mistaken catalog associations, individual exposure detections, image cutouts, simulated blends or point spread functions. To estimate a cross-match or deblending error rate one would need independently validated counterparts or a controlled injection and recovery test. The current comparison cannot establish mistakes in HSC, test the JWST pipeline, or determine the general usefulness of photometry. This is an independent analysis with no STScI endorsement.

[HSC field definitions](https://catalogs.mast.stsci.edu/hsc/summary-fields.html) · [HCV selection fields](https://catalogs.mast.stsci.edu/hsc/hcv-summary-fields.html) · [Data credits and terms](LICENSES.md)
