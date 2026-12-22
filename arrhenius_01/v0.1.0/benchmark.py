#!/usr/bin/env python3
"""EIT Arrhenius 01. Run the example, emit results or score an external JSON file."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parent
INPUT_SHA = "8c64987e748f6d3642a6b5ac3483876da6fd2ce344c4b40bd971f6d59aa09831"
KB = 1.380649e-23 / 1.602176634e-19
TOL = {"slope_K": 1e-7, "intercept": 1e-9, "r2": 1e-11, "energy_eV": 1e-11,
       "decrease_meV": 1e-9, "decrease_percent": 1e-9}


def read_fixture(path=ROOT / "inputs.csv"):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != INPUT_SHA:
        raise ValueError("input digest mismatch")
    return list(csv.DictReader(data.decode("ascii").splitlines()))


def fit(temps, currents, five_places=False):
    if len(temps) != len(currents) or len(temps) < 3:
        raise ValueError("need at least three matched pairs")
    if not all(type(v) in (int, float) and math.isfinite(v) and v > 0
               for seq in (temps, currents) for v in seq):
        raise ValueError("temperatures and currents must be positive and finite")
    x = [1 / t for t in temps]
    y = [math.log(i) for i in currents]
    if five_places:
        x, y = ([round(v, 5) for v in values] for values in (x, y))
    if len(set(x)) != len(x) or len(set(y)) == 1:
        raise ValueError("need distinct inverse temperatures and nonconstant log currents")
    xm, ym = fmean(x), fmean(y)
    xx = math.fsum((v - xm)**2 for v in x)
    xy = math.fsum((u - xm)*(v - ym) for u, v in zip(x, y))
    slope = xy / xx
    intercept = ym - slope*xm
    residuals = math.fsum((v - slope*u - intercept)**2 for u, v in zip(x, y))
    total = math.fsum((v - ym)**2 for v in y)
    return dict(slope_K=slope, intercept=intercept, r2=1 - residuals/total,
                energy_eV=-KB*slope)


def compute(rows):
    def column(name):
        return [float(row[name]) for row in rows]
    fits = {}
    t = column("temp_K")
    for series in ("review", "article", "source_mean"):
        values = column(series + "_nA")
        fits[series] = fit(t, values)
        if series != "source_mean":
            fits[series + "_5dp"] = fit(t, values, True)
    original = fits["review"]["energy_eV"]
    delta = original - fits["article"]["energy_eV"]
    return {"fits": fits, "change": {"decrease_meV": 1000*delta,
                                     "decrease_percent": 100*delta/original}}


def log_matches(rows, column):
    # Retain the number of decimal places recorded separately for each cell.
    return sum(round(math.log(float(row[column])), len(row["fig5f_ln"].split(".")[1]))
               == float(row["fig5f_ln"]) for row in rows)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key " + key)
        result[key] = value
    return result


def load(path):
    if path.stat().st_size > 65536:
        raise ValueError("JSON file exceeds 64 KiB")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def score(candidate, expected):
    """Return a list of errors. Missing, extra and non-numeric fields fail."""
    errors = []

    def check(a, b, key):
        if isinstance(b, dict):
            if type(a) is not dict or set(a) != set(b):
                errors.append(key + " has the wrong fields")
                return
            for name in b:
                check(a[name], b[name], key + "." + name)
        elif (type(a) not in (float, int) or not -1e100 < a < 1e100
              or not math.isclose(a, b, rel_tol=0, abs_tol=TOL[key.split(".")[-1]])):
            errors.append(f"{key} expected {b!r}, got {a!r}")

    check(candidate, expected, "result")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--emit", action="store_true", help="write computed JSON to stdout")
    mode.add_argument("--score", type=Path, metavar="FILE", help="check candidate JSON")
    args = parser.parse_args()
    rows = read_fixture()
    if args.emit:
        print(json.dumps(compute(rows), indent=2, allow_nan=False))
        return
    candidate = load(args.score) if args.score is not None else compute(rows)
    errors = score(candidate, load(ROOT / "expected.json"))
    if errors:
        raise SystemExit("FAIL\n" + "\n".join(errors))
    print("PASS | 22 numerical fields | 5 fits and 2 changes")
    if args.score is None:
        matches = [log_matches(rows, k + "_nA") for k in ("review", "article", "source_mean")]
        if matches != [5, 0, 0]:
            raise SystemExit("FAIL | unexpected log matches")
        print("Log matches out of 5 (review, article, source mean):", *matches)
        for name, result in candidate["fits"].items():
            print(f"{name:14s} {result['energy_eV']:.12f} eV")
        change = candidate["change"]
        print(f"Decrease: {change['decrease_meV']:.9f} meV, {change['decrease_percent']:.9f}%")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, OverflowError, RecursionError) as error:
        raise SystemExit(f"FAIL | {error}")
