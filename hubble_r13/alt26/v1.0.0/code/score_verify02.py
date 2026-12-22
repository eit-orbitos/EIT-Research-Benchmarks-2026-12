#!/usr/bin/env python3
"""Frozen ALT26 scorer implementing the timestamped SCORING_PROTOCOL.md."""
import csv
import hashlib
import json
import math
import shutil
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parent.parent
TRUTH = ROOT / "truth"
ASEC = 180.0 * 3600.0 / np.pi
METHODS = ["MEAN", "R09", "R10_A13_FULL37", "R11_MEDIAN", "EIT_R13_PRE04", "HYBRID",
           "ABLATION_NO_MIDPOINT_BLEND", "ABLATION_ANCHOR_MEAN_MIDPOINT", "ABLATION_EIT_ORIENTATION",
           "ABLATION_FIXED_POSITIVE_ORDERING", "ABLATION_PHOTOMETRIC_ORIENTATION"]
PRED_SHA = "38f9b8a798d5b42186e99e2827f0a352dddd9b2e8ca24794c67fd63029aa2c98"
TIE = 1e-6


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream, strict=True))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No rows for {path}")
    fields = list(rows[0])
    for row in rows:
        fields.extend(k for k in row if k not in fields)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)


def unit(x):
    x = np.asarray(x, dtype=float)
    n = np.linalg.norm(x)
    if n <= 1e-14 or not math.isfinite(n):
        raise ValueError("Undefined unit direction")
    return x / n


def vector(ra, dec):
    ra, dec = float(ra), float(dec)
    if not math.isfinite(ra) or not math.isfinite(dec) or not 0 <= ra < 360 or not -90 <= dec <= 90:
        raise ValueError("Invalid spherical coordinate")
    a, d = np.radians([ra, dec])
    return np.array([np.cos(a)*np.cos(d), np.sin(a)*np.cos(d), np.sin(d)])


def distance(x, y):
    return math.atan2(np.linalg.norm(np.cross(x, y)), float(x @ y)) * ASEC


def frame(c):
    z = np.cross([0.0, 0.0, 1.0], c)
    if np.linalg.norm(z) < 1e-14:
        z = np.cross([1.0, 0.0, 0.0], c)
    e = unit(z)
    return e, np.cross(c, e)


def flatten(c, point, radius):
    y = point - (point @ c) * c
    n = np.linalg.norm(y)
    log = np.zeros(3) if n == 0 else y * math.atan2(n, float(point @ c)) / n
    e, north = frame(c)
    return complex(log @ e, log @ north) / radius


def axial_error(d, e):
    if abs(d) == 0 or abs(e) == 0:
        return None
    ratio = d * e.conjugate()
    return abs(math.degrees(np.angle(ratio / abs(ratio)))) / 2.0


def signed_error(d, e):
    if abs(d) == 0 or abs(e) == 0:
        return None
    ratio = d * e.conjugate()
    return abs(math.degrees(np.angle(ratio / abs(ratio))))


def percentile(values, q):
    return float(np.percentile(np.asarray(values, dtype=float), q))


def holm(pvalues):
    ordered = sorted((k for k in pvalues if pvalues[k] is not None), key=lambda k: (pvalues[k], k))
    m = len(ordered)
    adjusted, running = {}, 0.0
    for rank, key in enumerate(ordered):
        running = max(running, min(1.0, (m-rank)*pvalues[key]))
        adjusted[key] = running
    return adjusted


def randomization(delta, signs, observed=None):
    delta = np.asarray(delta, dtype=float)
    observed = float(delta.mean()) if observed is None else observed
    sim = (delta * signs).mean(axis=1)
    return {"mean_difference": observed,
            "one_sided_less_p": float((1 + int(np.sum(sim <= observed))) / (len(sim)+1)),
            "two_sided_p": float((1 + int(np.sum(np.abs(sim) >= abs(observed)))) / (len(sim)+1))}


def calibration(probabilities, labels):
    p = np.asarray(probabilities, dtype=float)
    y = np.asarray(labels, dtype=float)
    clipped = np.clip(p, 1e-12, 1-1e-12)
    ece = 0.0
    for low in np.linspace(0, .9, 10):
        mask = (p >= low) & (p < low+.1 if low < .9 else p <= 1)
        if mask.any():
            ece += float(mask.mean()) * abs(float(p[mask].mean())-float(y[mask].mean()))
    return {"brier_score": float(np.mean((p-y)**2)),
            "log_loss": float(-np.mean(y*np.log(clipped)+(1-y)*np.log(1-clipped))),
            "expected_calibration_error_10bin": ece}


def main():
    (ROOT / "logs").mkdir(exist_ok=True)
    if sha(ROOT / "FROZEN_PREDICTIONS.csv") != PRED_SHA:
        raise ValueError("BLOCKED_PREDICTION_INTEGRITY_FAILURE")
    ledger = json.loads((TRUTH / "TRUTH_RETRIEVAL_LEDGER.json").read_text())
    if ledger["verified_target_count"] != 52 or sha(TRUTH / "TRUTH_52.csv") != ledger["truth_sha256"]:
        raise ValueError("Truth dataset is incomplete or changed")
    timestamp = json.loads((ROOT / "timestamp" / "INDEPENDENT_TIMESTAMP" / "TIMESTAMP_CERTIFICATE.json").read_text())
    if timestamp["INDEPENDENT_TIMESTAMP"] != "VERIFIED" or ledger["truth_retrieval_started_utc"] <= timestamp["timestamp_time_utc"]:
        raise ValueError("Timestamp/truth order failure")
    shutil.copyfile(TRUTH / "TRUTH_52.csv", ROOT / "TRUTH_52.csv")
    predictions, truth = read(ROOT / "FROZEN_PREDICTIONS.csv"), read(ROOT / "TRUTH_52.csv")
    anchors = read(ROOT / "data" / "ANCHORS_104.csv")
    components = {r["GroupID"]: r for r in read(ROOT / "data" / "HYBRID_COMPONENTS.csv")}
    pred_by_id = {r["target"]: r for r in predictions}
    truth_by_id = {r["MatchID"]: r for r in truth}
    assert len(predictions) == len(truth) == 52 and set(pred_by_id) == set(truth_by_id)
    groups = sorted({r["GroupID"] for r in truth}, key=int)
    assert len(groups) == 26
    position_rows, pair_rows = [], []
    geometry = {}
    for group in groups:
        trows = sorted([r for r in truth if r["GroupID"] == group], key=lambda r: r["role"])
        prows = sorted([pred_by_id[r["MatchID"]] for r in trows], key=lambda r: r["role"])
        refs = [r for r in anchors if r["GroupID"] == group]
        if len(trows) != 2 or len(refs) != 4:
            raise ValueError(f"Incomplete field {group}")
        avec = np.array([vector(r["MatchRA"], r["MatchDec"]) for r in refs])
        c = unit(avec.sum(axis=0))
        radius = max(distance(c, a)/ASEC for a in avec)
        actual = [vector(r["MatchRA"], r["MatchDec"]) for r in trows]
        n1, n2 = [flatten(c, x, radius) for x in actual]
        n, e = (n1+n2)/2, (n1-n2)/2
        geometry[group] = {"c": c, "radius": radius, "actual": actual, "n": n, "e": e,
                           "filter": trows[0]["Filter"]}
        for method in METHODS:
            points = [vector(r[f"RA_{method}_deg"], r[f"Dec_{method}_deg"]) for r in prows]
            errors = [distance(p, x) for p, x in zip(points, actual)]
            swapped = [distance(points[0], actual[1]), distance(points[1], actual[0])]
            for target, pred, point, error in zip(trows, prows, points, errors):
                position_rows.append({"GroupID": group, "Filter": trows[0]["Filter"], "MatchID": target["MatchID"],
                                      "role": target["role"], "method": method, "position_error_arcsec": error,
                                      "position_error_squared": error*error, "predicted_RA_deg": pred[f"RA_{method}_deg"],
                                      "predicted_Dec_deg": pred[f"Dec_{method}_deg"], "truth_RA_deg": target["MatchRA"],
                                      "truth_Dec_deg": target["MatchDec"]})
            p1, p2 = [flatten(c, x, radius) for x in points]
            m, d = (p1+p2)/2, (p1-p2)/2
            assigned, oracle = float(np.mean(errors)), float(np.mean(swapped))
            gain = oracle-assigned
            midpoint_sq = abs(m-n)**2
            length_sq = (abs(d)-abs(e))**2
            direction_sq = 2*(abs(d)*abs(e)-(d*e.conjugate()).real)
            total = midpoint_sq+length_sq+direction_sq
            independent = .5*(abs((m+d)-(n+e))**2+abs((m-d)-(n-e))**2)
            if abs(total-independent) > 1e-12 * max(1.0, abs(total), abs(independent)):
                raise ValueError(f"R12 identity failure {group}/{method}")
            labels = ["midpoint", "separation_length", "direction"]
            values = [midpoint_sq, length_sq, direction_sq]
            pair_rows.append({"GroupID": group, "Filter": trows[0]["Filter"], "method": method,
                "position_mean_arcsec": assigned, "position_squared_sum": sum(x*x for x in errors),
                "position_oracle_mean_arcsec": min(assigned, oracle), "assignment_swapped_cost_arcsec": oracle,
                "assignment_gain_arcsec": gain, "assignment_verdict": "win" if gain > TIE else "loss" if gain < -TIE else "tie",
                "excess_assignment_cost_arcsec": max(0.0, -gain),
                "predicted_separation_arcsec": distance(*points), "actual_separation_arcsec": distance(*actual),
                "separation_abs_error_arcsec": abs(distance(*points)-distance(*actual)),
                "midpoint_error_arcsec": abs(m-n)*radius*ASEC,
                "unsigned_orientation_error_deg": axial_error(d, e), "signed_direction_error_deg": signed_error(d, e),
                "R12_midpoint_squared_normalized": midpoint_sq, "R12_length_squared_normalized": length_sq,
                "R12_direction_squared_normalized": direction_sq, "R12_total_squared_normalized": total,
                "R12_independent_total_squared_normalized": independent,
                "R12_midpoint_arcsec": math.sqrt(midpoint_sq)*radius*ASEC,
                "R12_length_arcsec": math.sqrt(length_sq)*radius*ASEC,
                "R12_direction_arcsec": math.sqrt(max(0.0, direction_sq))*radius*ASEC,
                "R12_dominant_component": labels[int(np.argmax(values))]})
        eit = next(r for r in pair_rows if r["GroupID"] == group and r["method"] == "EIT_R13_PRE04")
        # Recompute only the frozen geometric labels, never the predictions.
        ep = [vector(r["RA_EIT_R13_PRE04_deg"], r["Dec_EIT_R13_PRE04_deg"]) for r in prows]
        e1, e2 = [flatten(c, x, radius) for x in ep]
        eit_split = (e1-e2)/2
        ordering_target = int((e*eit_split.conjugate()).real >= 0)
        comp = components[group]
        for row in pair_rows:
            if row["GroupID"] == group:
                row["assignment_p_plus"] = float(comp["assignment_p_plus"]) if row["method"] == "HYBRID" else None
                row["assignment_confidence"] = float(comp["assignment_confidence"]) if row["method"] == "HYBRID" else None
                row["assignment_ambiguous"] = comp["assignment_ambiguous"] if row["method"] == "HYBRID" else None
                row["assignment_ordering_target"] = ordering_target if row["method"] == "HYBRID" else None
    assert len(position_rows) == 572 and len(pair_rows) == 286
    write_csv(ROOT / "ALL_572_POSITION_ERRORS.csv", position_rows)
    write_csv(ROOT / "ALL_286_PAIR_SCORES.csv", pair_rows)
    write_csv(ROOT / "MIDPOINT_ERRORS.csv", [{k: r[k] for k in ["GroupID", "Filter", "method", "midpoint_error_arcsec"]} for r in pair_rows])
    write_csv(ROOT / "ORIENTATION_ERRORS.csv", [{k: r[k] for k in ["GroupID", "Filter", "method", "unsigned_orientation_error_deg", "signed_direction_error_deg"]} for r in pair_rows])
    write_csv(ROOT / "ASSIGNMENT_RESULTS.csv", [{k: r[k] for k in ["GroupID", "Filter", "method", "assignment_gain_arcsec",
        "assignment_verdict", "position_mean_arcsec", "assignment_swapped_cost_arcsec", "position_oracle_mean_arcsec",
        "excess_assignment_cost_arcsec", "assignment_p_plus", "assignment_confidence", "assignment_ambiguous", "assignment_ordering_target"]} for r in pair_rows])
    write_csv(ROOT / "R12_DECOMPOSITION.csv", [{k: r[k] for k in ["GroupID", "Filter", "method", "R12_midpoint_squared_normalized",
        "R12_length_squared_normalized", "R12_direction_squared_normalized", "R12_total_squared_normalized",
        "R12_independent_total_squared_normalized", "R12_midpoint_arcsec", "R12_length_arcsec", "R12_direction_arcsec",
        "R12_dominant_component", "excess_assignment_cost_arcsec"]} for r in pair_rows])
    # Aggregate all methods on identical observations.
    ranking = []
    for method in METHODS:
        pos = [r for r in position_rows if r["method"] == method]
        pairs = [r for r in pair_rows if r["method"] == method]
        errors = np.array([r["position_error_arcsec"] for r in pos])
        pair_pos = np.array([r["position_mean_arcsec"] for r in pairs])
        unsigned = [r["unsigned_orientation_error_deg"] for r in pairs if r["unsigned_orientation_error_deg"] is not None]
        signed = [r["signed_direction_error_deg"] for r in pairs if r["signed_direction_error_deg"] is not None]
        gains = np.array([r["assignment_gain_arcsec"] for r in pairs])
        verdicts = [r["assignment_verdict"] for r in pairs]
        row = {"method": method, "fields": len(pairs), "targets": len(pos),
            "MAE_position_arcsec": float(errors.mean()), "RMSE_position_arcsec": float(np.sqrt(np.mean(errors**2))),
            "median_position_arcsec": float(np.median(errors)), "p95_position_arcsec": percentile(errors, 95),
            "worst_field_position_arcsec": float(pair_pos.max()),
            "MAE_separation_arcsec": float(np.mean([r["separation_abs_error_arcsec"] for r in pairs])),
            "MAE_midpoint_arcsec": float(np.mean([r["midpoint_error_arcsec"] for r in pairs])),
            "MAE_unsigned_orientation_deg": float(np.mean(unsigned)) if unsigned else None,
            "unsigned_defined_fields": len(unsigned),
            "MAE_signed_direction_deg": float(np.mean(signed)) if signed else None,
            "assignment_wins": verdicts.count("win"), "assignment_losses": verdicts.count("loss"),
            "assignment_ties": verdicts.count("tie"), "assignment_accuracy": verdicts.count("win")/len(pairs),
            "mean_assignment_gain_arcsec": float(gains.mean()),
            "oracle_MAE_position_arcsec": float(np.mean([r["position_oracle_mean_arcsec"] for r in pairs])),
            "R12_midpoint_dominant_fields": sum(r["R12_dominant_component"] == "midpoint" for r in pairs),
            "R12_length_dominant_fields": sum(r["R12_dominant_component"] == "separation_length" for r in pairs),
            "R12_direction_dominant_fields": sum(r["R12_dominant_component"] == "direction" for r in pairs),
            "assignment_brier_score": None, "assignment_log_loss": None, "assignment_ECE_10bin": None,
            "mean_assignment_confidence": None, "ambiguous_fields": None}
        if method == "HYBRID":
            cal = calibration([r["assignment_p_plus"] for r in pairs], [r["assignment_ordering_target"] for r in pairs])
            row.update({"assignment_brier_score": cal["brier_score"], "assignment_log_loss": cal["log_loss"],
                        "assignment_ECE_10bin": cal["expected_calibration_error_10bin"],
                        "mean_assignment_confidence": float(np.mean([r["assignment_confidence"] for r in pairs])),
                        "ambiguous_fields": sum(r["assignment_ambiguous"] == "True" for r in pairs)})
        ranking.append(row)
    for metric, key in [("MAE_position_arcsec", "position_rank"), ("MAE_separation_arcsec", "separation_rank")]:
        ordered = sorted(ranking, key=lambda r: (r[metric], r["method"]))
        for rank, row in enumerate(ordered, 1):
            row[key] = rank
    write_csv(ROOT / "MODEL_RANKING.csv", ranking)

    rng = np.random.default_rng(13102)
    indices = rng.integers(0, len(groups), (100000, len(groups)))
    rng_signs = np.random.default_rng(13103)
    signs = 2*rng_signs.integers(0, 2, (99999, len(groups)))-1
    bootstrap = {"schema": "R13-VERIFY02-BOOTSTRAP-V1", "resamples": 100000, "seed": 13102,
                 "fields": len(groups), "confidence_level": .95, "methods": {}, "contrast_seed": 13103,
                 "randomization_draws": 99999}
    group_values = {}
    for method in METHODS:
        pairs = [r for r in pair_rows if r["method"] == method]
        values = {}
        for metric in ["position_mean_arcsec", "separation_abs_error_arcsec", "midpoint_error_arcsec",
                       "unsigned_orientation_error_deg", "signed_direction_error_deg", "assignment_gain_arcsec"]:
            vals = []
            for group in groups:
                selected = [r[metric] for r in pairs if r["GroupID"] == group and r[metric] is not None]
                vals.append(float(np.mean(selected)) if selected else np.nan)
            values[metric] = np.array(vals)
        group_values[method] = values
        result = {}
        for metric, vals in values.items():
            if not np.isfinite(vals).any():
                result[metric] = {"observed": None, "CI95": [None, None], "defined_fields": 0}
                continue
            samples = vals[indices]
            observed = float(np.nanmean(vals))
            means = np.nanmean(samples, axis=1)
            result[metric] = {"observed": observed, "CI95": [float(x) for x in np.nanpercentile(means, [2.5, 97.5])],
                              "defined_fields": int(np.isfinite(vals).sum())}
        bootstrap["methods"][method] = result
    (ROOT / "BOOTSTRAP_RESULTS.json").write_text(json.dumps(bootstrap, indent=2) + "\n")

    comparisons, tests = [], {"schema": "R13-VERIFY02-STATISTICAL-TESTS-V1", "alpha": .05,
        "primary_family": "HYBRID versus MEAN/R10_A13_FULL37/R11_MEDIAN positional error",
        "primary_contrasts": {}, "secondary_contrasts": {}, "leave_one_field_out": {},
        "assignment": {}, "subgroup_filter_exploratory": {}}
    primary_names = ["MEAN", "R10_A13_FULL37", "R11_MEDIAN"]
    primary_raw, secondary_raw = {}, {m: {} for m in ["midpoint_error_arcsec", "unsigned_orientation_error_deg", "signed_direction_error_deg"]}
    contrast_randomization = {}
    for baseline in [m for m in METHODS if m != "HYBRID"]:
        h = group_values["HYBRID"]["position_mean_arcsec"]
        b = group_values[baseline]["position_mean_arcsec"]
        delta = h-b
        rand = randomization(delta, signs)
        contrast_randomization[baseline] = rand
        boot_means = delta[indices].mean(axis=1)
        hr = next(r for r in ranking if r["method"] == "HYBRID")
        br = next(r for r in ranking if r["method"] == baseline)
        improvement = 100*(br["MAE_position_arcsec"]-hr["MAE_position_arcsec"])/br["MAE_position_arcsec"]
        loo = (delta.sum()-delta)/(len(delta)-1)
        effect = float(delta.mean()/np.std(delta, ddof=1)) if np.std(delta, ddof=1) > 0 else None
        row = {"model": "HYBRID", "baseline": baseline, "fields": len(groups),
            "HYBRID_MAE_position_arcsec": hr["MAE_position_arcsec"], "baseline_MAE_position_arcsec": br["MAE_position_arcsec"],
            "absolute_improvement_arcsec": br["MAE_position_arcsec"]-hr["MAE_position_arcsec"],
            "percentage_improvement": improvement, "paired_mean_HYBRID_minus_baseline_arcsec": float(delta.mean()),
            "paired_difference_CI95_low": float(np.percentile(boot_means, 2.5)),
            "paired_difference_CI95_high": float(np.percentile(boot_means, 97.5)),
            "paired_dz": effect, "randomization_one_sided_less_p": rand["one_sided_less_p"],
            "randomization_two_sided_p": rand["two_sided_p"], "primary_contrast": baseline in primary_names,
            "LOO_difference_min": float(loo.min()), "LOO_difference_max": float(loo.max()),
            "LOO_sign_reversals_from_full": int(np.sum(np.sign(loo) != np.sign(delta.mean()))),
            "worst_influence_GroupID": groups[int(np.argmax(np.abs(delta)))]}
        comparisons.append(row)
        tests["leave_one_field_out"][baseline] = {k: row[k] for k in ["LOO_difference_min", "LOO_difference_max", "LOO_sign_reversals_from_full", "worst_influence_GroupID"]}
        if baseline in primary_names:
            primary_raw[baseline] = rand["one_sided_less_p"]
            tests["primary_contrasts"][baseline] = dict(rand, paired_dz=effect,
                percentage_improvement=improvement, bootstrap_CI95=[row["paired_difference_CI95_low"], row["paired_difference_CI95_high"]])
        for metric in secondary_raw:
            hd, bd = group_values["HYBRID"][metric], group_values[baseline][metric]
            valid = np.isfinite(hd) & np.isfinite(bd)
            delta2 = hd[valid]-bd[valid]
            r2 = randomization(delta2, signs[:, valid]) if len(delta2) else {"mean_difference": None, "one_sided_less_p": None, "two_sided_p": None}
            secondary_raw[metric][baseline] = r2["two_sided_p"]
            tests["secondary_contrasts"].setdefault(metric, {})[baseline] = r2
    primary_adjusted = holm(primary_raw)
    for baseline, adjusted in primary_adjusted.items():
        tests["primary_contrasts"][baseline]["holm_one_sided_adjusted_p"] = adjusted
        tests["primary_contrasts"][baseline]["significant_superiority"] = adjusted < .05 and tests["primary_contrasts"][baseline]["mean_difference"] < 0
        next(r for r in comparisons if r["baseline"] == baseline)["holm_primary_one_sided_p"] = adjusted
    for metric, raw in secondary_raw.items():
        adjusted = holm(raw)
        for baseline in adjusted:
            tests["secondary_contrasts"][metric][baseline]["holm_two_sided_adjusted_p"] = adjusted[baseline]
    write_csv(ROOT / "MODEL_COMPARISON.csv", comparisons)

    hp = [r for r in pair_rows if r["method"] == "HYBRID"]
    wins = sum(r["assignment_verdict"] == "win" for r in hp)
    losses = sum(r["assignment_verdict"] == "loss" for r in hp)
    ties = sum(r["assignment_verdict"] == "tie" for r in hp)
    exact = float(binomtest(wins, wins+losses, .5).pvalue) if wins+losses else 1.0
    gains = group_values["HYBRID"]["assignment_gain_arcsec"]
    assignment_random = randomization(gains, signs)
    tests["assignment"] = {"wins": wins, "losses": losses, "ties": ties,
        "accuracy": wins/len(hp), "exact_two_sided_binomial_p": exact,
        "randomization_gain": assignment_random, "chance_probability": .5,
        "calibration": calibration([r["assignment_p_plus"] for r in hp], [r["assignment_ordering_target"] for r in hp])}
    subgroup_raw = {}
    for filter_name in sorted({r["Filter"] for r in pair_rows}):
        selected_groups = [g for g in groups if any(r["GroupID"] == g and r["Filter"] == filter_name for r in pair_rows)]
        if len(selected_groups) < 2:
            continue
        idx = np.array([g in selected_groups for g in groups])
        for baseline in primary_names:
            delta = (group_values["HYBRID"]["position_mean_arcsec"]-group_values[baseline]["position_mean_arcsec"])[idx]
            result = randomization(delta, signs[:, idx])
            key = f"{filter_name}|{baseline}"
            subgroup_raw[key] = result["two_sided_p"]
            tests["subgroup_filter_exploratory"][key] = dict(result, fields=len(selected_groups), exploratory=True)
    subgroup_adjusted = holm(subgroup_raw) if subgroup_raw else {}
    for key, value in subgroup_adjusted.items():
        tests["subgroup_filter_exploratory"][key]["holm_adjusted_p"] = value
    hr = next(r for r in ranking if r["method"] == "HYBRID")
    primary_yes = all(tests["primary_contrasts"][b]["significant_superiority"] for b in primary_names)
    r11_worse_or_equal = hr["MAE_position_arcsec"] >= next(r for r in ranking if r["method"] == "R11_MEDIAN")["MAE_position_arcsec"]
    positional = "YES" if primary_yes else "NO" if r11_worse_or_equal else "INCONCLUSIVE"
    assignment_status = "YES" if wins/len(hp) > .5 and max(exact, assignment_random["two_sided_p"]) < .05 else "NO" if wins/len(hp) <= .5 and max(exact, assignment_random["two_sided_p"]) >= .05 else "INCONCLUSIVE"
    tests["decision"] = {"HYBRID_POSITIONAL_IMPROVEMENT": positional, "ASSIGNMENT_SIGNIFICANCE": assignment_status,
        "EIT_PREDICTIVE_SUPERIORITY": "ESTABLISHED" if positional == "YES" and all(v["LOO_sign_reversals_from_full"] == 0 for v in tests["leave_one_field_out"].values()) else "NOT_ESTABLISHED",
        "instrument_subgroup": "NOT_AVAILABLE_NO_INSTRUMENT_METADATA"}
    (ROOT / "STATISTICAL_TESTS.json").write_text(json.dumps(tests, indent=2) + "\n")
    summary = {"status": "PASS", "models": len(METHODS), "fields": len(groups), "position_evaluations": len(position_rows),
               "pair_evaluations": len(pair_rows), "HYBRID_position_MAE_arcsec": hr["MAE_position_arcsec"],
               "HYBRID_position_rank": hr["position_rank"], "decision": tests["decision"]}
    # Actual preregistered separation-preservation check, independent of positional metrics.
    max_sep = 0.0
    for group in groups:
        hsep = next(r["predicted_separation_arcsec"] for r in pair_rows if r["GroupID"] == group and r["method"] == "HYBRID")
        rsep = next(r["predicted_separation_arcsec"] for r in pair_rows if r["GroupID"] == group and r["method"] == "R11_MEDIAN")
        max_sep = max(max_sep, abs(hsep-rsep))
    summary["HYBRID_separation_preservation_max_arcsec"] = max_sep
    summary["HYBRID_separation_preservation"] = "PASS" if max_sep <= TIE else "FAIL"
    (ROOT / "logs" / "scoring_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
