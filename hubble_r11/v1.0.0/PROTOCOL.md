# EIT R11 · Paired angular separation benchmark · v1.0.0

Forecast protocol, 21 December 2026. This is an independent research use of public Hubble catalog records. STScI and NASA have not evaluated or endorsed this experiment. The test withholds catalog coordinates from forecasting. It is not a prediction of a future observation.

## Scope and split

All 1,192 MatchIDs used as targets or anchors through R10 were excluded. Use the existing HCV non-positional snapshot with ExpertClass = 1, AutoClass in {1,2}, FilterDetFlag = 1, first VarQualFlag character A, at least five observations and finite MeanMag. Among groups with six eligible IDs in one band, choose the largest such band with ASCII tie break. Order IDs by ascending SHA-256 of ASCII R11|GroupID|Filter|MatchID. The first two give T1,T2 and the next four give the reference sources. Use all 28 eligible groups. IDs are new, sky fields are reused. All 112 reference coordinates come from HSC v3 summary MagAper2. The objects are high-confidence variables. Their stellar nature is not established individually. The four references share the image group with the targets. They are not selected by proximity to any held-out coordinate.

## Methods

The anchor mean c is the unit-normalized vector sum. Distances are shortest great-circle arcs. Baseline R10 uses its unchanged field-excluded calibration on the older 36 training pairs per prediction. For each new field it produces tangent vectors m+d and m−d at c. Coefficients for these groups must equal those recorded in R10. The midpoint m is in the log plane and need not equal the spherical midpoint.

R11 estimates S as the median of the six pairwise distances among the four reference directions (average of order statistics 3 and 4). This is an untuned, robust estimate of within-field angular scale chosen for this test. It is computed independently of R10's predicted length, target magnitudes and prior target separations. It shares the anchors with R10, so statistical independence is not claimed. Use radians internally. Given d ≠ 0 and u = d / ||d||, choose t ≥ 0 by bisection so that

    dist(exp_c(m+t u), exp_c(m−t u)) = S.

T1 takes the plus sign. Preserve the original R10 midpoint and signed tangent direction. Verify the separation to 0.000001 arcsec. No fallback azimuth or post-reveal rotation is permitted. Zero directions or failed bracketing make the test incomplete.

## Freeze and scoring

Save the prediction table and the protocol before retrieving any new target position. After freeze require exactly one HSC v3 summary MagAper2 row per MatchID. Preserve direct URLs and original bytes. Use catalog MatchRA and MatchDec in degrees with no epoch propagation. No fitting, target substitutions, trimming or removals. Missing or ambiguous lookup means incomplete. Use atan2 of cross-product length and dot product, with a separate haversine cross-check. Display errors in arcseconds.

Primary endpoint is the mean paired reduction in absolute separation error, |S10−Sobs| minus |S11−Sobs|. Positive favors R11. Use the 28 fields as sampling units in numeric GroupID order, 20,000 whole-field percentile bootstrap resamples from NumPy default_rng(11138). Treat a positive estimate with the two-sided 95% interval entirely above zero as evidence of improvement in this panel. Report medians, field wins, ties, absolute underestimation counts and leave-one-field-out sensitivity. The anchor mean forecasts zero separation.

Also report position error for each source, field means, overall mean, median, RMSE, hits within 1, 3, 60 and 3600 arcsec, and paired differences against R10 and the mean. Distinguish improvement in separation from position accuracy. For assignment compare the two original errors with the errors after swapping the two forecasts in that field. A smaller original sum wins. Report wins, ties, and T = mean across fields of swapped minus assigned field mean errors. The secondary one-sided randomization test under conditional label exchangeability uses 99,999 rows of signs from 2*default_rng(11137).integers(0,2,size=(99999,28))−1 and (1 + count of simulated T ≥ observed T)/100000. Identical shared forecasts cannot discriminate. Intervals assume independent groups. Report a sensitivity flag for sources within one arcsecond of prior records, anchors or partners and group overlap via intersecting anchor caps. No multiple-endpoint discovery claim.

[HSC](https://catalogs.mast.stsci.edu/hsc/summary-fields.html) · [HCV](https://catalogs.mast.stsci.edu/hsc/hcv-summary-fields.html) · [MAST API](https://catalogs.mast.stsci.edu/docs/hsc.html)
