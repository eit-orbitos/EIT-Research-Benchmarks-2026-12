"""Offline comparison of two-position forecasts with Hubble match coordinates.

Python 3.9+ standard library. Run with --help for the command line interface.
"""
import argparse
import csv
import json
import math
import re
import statistics
import sys
from pathlib import Path

BASE = ("R11", "R10", "mean")
IDS = ("GroupID", "role", "target", "partner")
SKY = ("MatchID", "MatchRA", "MatchDec")
CANDIDATE = ("target", "RA_deg", "Dec_deg")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(value):
    require(re.fullmatch(r"[1-9][0-9]*", value), "Expected a positive decimal integer ID")
    return value


def read_rows(path, required, *, forecast=False, exact=False):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        require(header and all(v.strip() == v and v for v in header), "Malformed CSV header")
        fields = {col.casefold() for col in header}
        require(len(fields) == len(header), "Duplicate CSV header")
        require(set(required).issubset(header), "Missing required field(s) in " + Path(path).name)
        if exact:
            require(set(required) == set(header), "Unexpected candidate columns")
        if forecast:
            # Guard against passing a scored export as a sealed forecast table.
            banned = ("matchra", "matchdec", "hsc_", "truth", "actual_", "observed_",
                      "err_", "error_", "verdict", "pair_verdict", "swap_gain", "loss_")
            require(not any(name.startswith(banned) for name in fields),
                    "Forecast input contains result or catalog-position fields")
        for values in reader:
            require(len(header) == len(values), f"Malformed CSV record near line {reader.line_num}")
            row = dict(zip(header, values))
            require(all(row[k].strip() for k in required), f"Missing value near line {reader.line_num}")
            yield row


def coord(ra, dec):
    a, d = float(ra), float(dec)
    require(0 <= a < 360 and -90 <= d <= 90, "RA or Dec outside its degree range")
    return a, d


def distance(x, y):
    """Great-circle distance in arcseconds via two complementary haversines."""
    a, d = x
    b, e = y
    delta = abs(math.remainder(b - a, 360.0))
    rad = math.radians
    w = (math.cos(rad(d)) * math.cos(rad(e))) if max(abs(d), abs(e)) < 90.0 else 0.0
    # Evaluate cos²(angle/2) directly, avoiding 1 - h near antipodal directions.
    h = math.sin(rad((e - d) / 2)) ** 2 + w * math.sin(rad(delta / 2)) ** 2
    k = math.sin(rad((e + d) / 2)) ** 2 + w * math.sin(rad((180.0 - delta) / 2)) ** 2
    return 7200.0 * math.degrees(math.atan2(math.sqrt(h), math.sqrt(k)))


def forecasts(pred_csv, candidate_csv):
    required = IDS + tuple(f"{k}_{m}_deg" for m in BASE for k in ("RA", "Dec"))
    groups, positions, partners = {}, {}, {}
    for row in read_rows(pred_csv, required, forecast=True):
        g, role = identifier(row["GroupID"]), row["role"]
        target, partner = identifier(row["target"]), identifier(row["partner"])
        require(role in ("T1", "T2"), f"Invalid role in field {g}")
        require(role not in groups.setdefault(g, {}), f"Duplicate role in field {g}")
        require(target not in positions, f"Duplicate target {target}")
        groups[g][role] = target
        partners[target] = partner
        positions[target] = {m: coord(row[f"RA_{m}_deg"], row[f"Dec_{m}_deg"]) for m in BASE}
    require(groups, "Empty forecast panel")
    for g, pair in groups.items():
        require(set(pair) == {"T1", "T2"}, f"Incomplete field {g}")
        a, b = pair["T1"], pair["T2"]
        require((partners[a], partners[b]) == (b, a), f"Nonreciprocal targets in field {g}")
        require(positions[a]["mean"] == positions[b]["mean"], f"Nonshared mean in field {g}")
    if candidate_csv is not None:
        missing = set(positions)
        for row in read_rows(candidate_csv, CANDIDATE, forecast=True, exact=True):
            i = identifier(row["target"])
            require(i in missing, f"Duplicate or unexpected candidate ID {i}")
            missing.remove(i)
            positions[i]["candidate"] = coord(row["RA_deg"], row["Dec_deg"])
        require(not missing, "Candidate panel is incomplete")
    return groups, positions


def match_positions(truth_csv, groups, ids):
    truth = {}
    labels = {target: (g, role) for g, pair in groups.items() for role, target in pair.items()}
    for row in read_rows(truth_csv, SKY):
        i = identifier(row["MatchID"])
        require(i in ids and i not in truth, f"Duplicate or unexpected catalog ID {i}")
        g, role = labels[i]
        require(row.get("GroupID", g) == g and row.get("role", role) == role,
                f"Inconsistent catalog group or role for {i}")
        truth[i] = coord(row["MatchRA"], row["MatchDec"])
    require(truth.keys() == ids, "Catalog panel is incomplete")
    return truth


def summarize(errors, pairs, m):
    raw = [e[m] for e in errors.values()]
    rows = [p["methods"][m] for p in pairs.values()]
    wins = [r["verdict"] for r in rows]
    residuals = [r["abs_sep_error_arcsec"] for r in rows]
    avg = statistics.fmean
    med = statistics.median
    return {
        "mean_arcsec": avg(raw),
        "median_arcsec": med(raw),
        "rmse_arcsec": math.sqrt(avg(v * v for v in raw)),
        "correct": wins.count("correct"),
        "swapped": wins.count("swapped"),
        "ties": wins.count("tie"),
        "T_arcsec": avg(r["swap_gain_arcsec"] for r in rows),
        "mean_abs_sep_error_arcsec": avg(residuals),
        "median_abs_sep_error_arcsec": med(residuals),
        "median_sep_arcsec": med(r["separation_arcsec"] for r in rows),
        "within": {str(t): sum(x <= t for x in raw) for t in (1, 3, 60, 3600)},
    }


def evaluate(pred_csv, truth_csv, candidate_csv=None):
    """Return JSON-ready measurements. The input files are only read."""
    groups, predicted = forecasts(pred_csv, candidate_csv)
    methods = BASE + (("candidate",) if candidate_csv is not None else ())
    observed = match_positions(truth_csv, groups, set(predicted))
    pairs, errors = {}, {}
    for gid in sorted(groups, key=int):
        g = groups[gid]
        a, b = g["T1"], g["T2"]
        x, y = observed[a], observed[b]
        sep = distance(x, y)
        results = {}
        pairs[gid] = dict(T1=a, T2=b, observed_separation_arcsec=sep, methods=results)
        errors[a], errors[b] = {}, {}
        for m in methods:
            p, q = predicted[a][m], predicted[b][m]
            errors[a][m], errors[b][m] = distance(x, p), distance(y, q)
            assigned = (errors[a][m] + errors[b][m]) / 2
            swapped = (distance(x, q) + distance(y, p)) / 2
            gain = swapped - assigned
            estimate = distance(p, q)
            results[m] = dict(
                separation_arcsec=estimate,
                abs_sep_error_arcsec=abs(estimate - sep),
                assigned_arcsec=assigned,
                swapped_arcsec=swapped,
                swap_gain_arcsec=gain,
                verdict="correct" if gain > 0 else "swapped" if gain < 0 else "tie",
            )
    return dict(groups=len(groups), targets=len(observed), errors=errors, pairs=pairs,
                median_observed_separation_arcsec=statistics.median(
                    p["observed_separation_arcsec"] for p in pairs.values()),
                methods={m: summarize(errors, pairs, m) for m in methods})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("predictions", help="Frozen pair forecasts CSV")
    parser.add_argument("truth", help="Matched catalog CSV")
    parser.add_argument("--candidate", help="Additional target,RA_deg,Dec_deg forecasts CSV")
    parser.add_argument("--out", help="New JSON output file (default stdout, never overwrite)")
    args = parser.parse_args(argv)
    try:
        results = evaluate(args.predictions, args.truth, args.candidate)
        data = json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.out:
            with Path(args.out).open("x", encoding="utf8", newline="") as f:
                f.write(data)
        else:
            sys.stdout.write(data)
    except (csv.Error, ValueError, OSError, OverflowError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
