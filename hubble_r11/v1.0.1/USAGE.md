# Hubble pair comparison

This offline scorer accepts a paired set of predictions and a Hubble Source Catalog (HSC) position table. It answers three separate questions.

1. How far is each forecast from its catalog position?
2. How well does the forecast recover the angular separation of the two sources?
3. Would exchanging their labels lower the mean positional error?

A method can predict the separation exactly while reversing both identities. The synthetic test includes such a case.

## Quick start

Use Python 3.9 or later. No external packages, credentials or network connection are needed. Run these commands from the folder containing the script and its tests. Adjust the CSV paths to match their locations.

```sh
python3 -B -m unittest -v test_score_pairs
python3 -B score_pairs.py predictions.csv truth.csv --out results.json
python3 -B score_pairs.py predictions.csv truth.csv --candidate my_predictions.csv --out comparison.json
```

Omit `--out` to print the JSON. Existing output paths are protected. A validation error ends the CLI with status 2. The function is also available to Python callers.

```python
from score_pairs import evaluate

report = evaluate("predictions.csv", "truth.csv", candidate_csv="my_predictions.csv")
for method, scores in report["methods"].items():
    print(method, scores["mean_arcsec"], scores["mean_abs_sep_error_arcsec"],
          scores["correct"], scores["swapped"], scores["ties"])
```

## Input contracts

All files are UTF-8 CSVs with one header row. Use decimal degrees with RA in [0, 360) and Dec in [−90, 90]. Use positive integer IDs in canonical decimal notation. Column order and row order are immaterial. Catalog coordinates and forecast coordinates must use the same astrometric convention. This script performs no epoch propagation or frame transformation.

**Predictions** require these columns.

```csv
GroupID,role,target,partner,RA_R11_deg,Dec_R11_deg,RA_R10_deg,Dec_R10_deg,RA_mean_deg,Dec_mean_deg
```

Each GroupID has exactly two rows. The role is T1 or T2. Each target is a unique MatchID, and each partner is the other target in the same group. The mean coordinates must be exactly the same on both rows. Extra non-scoring metadata is allowed. Forecast inputs with recognizable observed coordinate, error or verdict columns are rejected.

**Truth** requires `MatchID,MatchRA,MatchDec`. Each forecast target occurs exactly once, and no other IDs are allowed. Additional HSC metadata may be present. If `GroupID` or `role` is present, its value must match the forecast. Coordinates are joined by exact MatchID. The scorer never searches by proximity.

**Candidate** is optional and requires exactly `target,RA_deg,Dec_deg`. Supply a forecast for every target and no other IDs. The evaluator obtains pair membership from the base prediction file. The candidate never alters baseline predictions. It appears as `candidate` in the report.

For a prospective experiment, finalize the selection, methods, comparison statistic and predictions before obtaining the truth table. Archive the predictions with a verifiable digest. Keep the prediction process separate from the evaluation process. Schema checks catch common file mix-ups but cannot establish that a predictor was blind. Any tuning after viewing the coordinates requires a fresh holdout for confirmation.

## Interpreting the JSON

- `errors[target][method]` is the angular distance from the assigned forecast to the catalog position in arcseconds. Target IDs and GroupIDs are JSON strings.
- `pairs[GroupID]` holds the two IDs and their catalog separation. Each `methods[method]` entry reports forecast separation, absolute separation error, mean assigned error, mean swapped error, signed gain and verdict.
- `methods[method]` at the top level summarizes the mean, median and root mean square errors over targets, inclusive hit counts within 1, 3, 60 and 3600 arcseconds, assignment counts, mean gain, mean and median absolute separation error, and median predicted separation. The observed median is `median_observed_separation_arcsec`.

Distances are calculated by complementary haversines, using both the sine and cosine half-angle squares to retain precision near zero and near antipodes. The separation error is the absolute difference between predicted and observed great-circle distances. The gain is the swapped mean error minus the assigned mean error for the same two positions. A positive value yields `correct`, a negative value yields `swapped` and exact zero yields `tie`. No rounding or tolerance is applied to select a winner. Near-zero gains may be sensitive to floating-point precision and measurement uncertainty.

The shared mean predicts the same position twice. It has zero predicted separation and ties every assignment test. The top-level `T_arcsec` is the unweighted average of field gains, so wins of different magnitudes contribute differently. The CLI reports measurements only. A large win count does not by itself establish statistical significance, source identity, a physical association between the sources or a scientific endorsement.
