#!/usr/bin/env python3
"""Reproduce five Arrhenius fits with 70-digit decimal and pairwise OLS.

Requires Python 3.11 or later and no external packages. Run without arguments
to check expected.json. Only --generate writes a new reference file.
"""

import argparse
import csv
import json
from decimal import Decimal as D, ROUND_HALF_EVEN, localcontext
from itertools import combinations
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FIELDS = ("temp_K", "review_nA", "article_nA", "source_mean_nA", "fig5f_ln")
STEP = D("0.00001")


def read_inputs(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(FIELDS).issubset(reader.fieldnames or ()):
            raise ValueError("Missing one or more input columns: " + ", ".join(FIELDS))
        rows = [{key: D(row[key]) for key in FIELDS} for row in reader]
    if len(rows) != 5 or len({row["temp_K"] for row in rows}) != 5:
        raise ValueError("Five distinct temperatures are required.")
    for row in rows:
        if not all(value.is_finite() for value in row.values()):
            raise ValueError("All input values must be finite.")
        if any(row[key] <= 0 for key in FIELDS[:-1]):
            raise ValueError("Temperatures and mean currents must be positive.")
    return rows


def pairwise_fit(rows, column, k_b, five_places=False):
    """Fit ln(I/nA) = intercept + slope / T with equal weights."""
    points = [(1 / row["temp_K"], row[column].ln()) for row in rows]
    if five_places:
        points = [(x.quantize(STEP), y.quantize(STEP)) for x, y in points]

    # Each pairwise sum is n times the corresponding centered sum.
    xx = xy = yy = D(0)
    for (x1, y1), (x2, y2) in combinations(points, 2):
        dx, dy = x1 - x2, y1 - y2
        xx += dx * dx
        xy += dx * dy
        yy += dy * dy
    if not xx or not yy:
        raise ValueError("The regression requires variation along both axes.")
    slope = xy / xx
    intercept = sum(y - slope * x for x, y in points) / len(points)
    return {
        "slope_K": slope,
        "intercept": intercept,
        "r2": xy * xy / (xx * yy),
        "energy_eV": -k_b * slope,
    }


def calculate(rows):
    with localcontext() as context:
        context.prec = 70
        context.rounding = ROUND_HALF_EVEN
        # Exact SI definitions in J/K and J/eV. Divide at working precision.
        k_b = D("1.380649e-23") / D("1.602176634e-19")
        # fig5f_ln is a recorded comparison column. All fit ordinates are
        # computed independently from the currents, including the 5dp fits.
        fits = {
            "review": pairwise_fit(rows, "review_nA", k_b),
            "article": pairwise_fit(rows, "article_nA", k_b),
            "source_mean": pairwise_fit(rows, "source_mean_nA", k_b),
            "review_5dp": pairwise_fit(rows, "review_nA", k_b, True),
            "article_5dp": pairwise_fit(rows, "article_nA", k_b, True),
        }
        original = fits["review"]["energy_eV"]
        decrease = original - fits["article"]["energy_eV"]
        return {
            "fits": {
                name: {key: float(value) for key, value in fit.items()}
                for name, fit in fits.items()
            },
            "change": {
                "decrease_meV": float(1000 * decrease),
                "decrease_percent": float(100 * decrease / original),
            },
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true",
                        help="write or replace expected.json instead of checking it")
    args = parser.parse_args()
    result = calculate(read_inputs(ROOT / "inputs.csv"))
    reference = ROOT / "expected.json"
    if args.generate:
        reference.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                             encoding="utf-8")
        print("Generated expected.json")
        return
    if not reference.is_file():
        raise SystemExit("FAIL: missing expected.json")
    expected = json.loads(reference.read_text(encoding="utf-8"))
    if result != expected:
        raise SystemExit("FAIL: expected.json differs from the recalculated results.\n"
                         + json.dumps(result, indent=2))
    print("PASS: all five fits and both changes match expected.json")


if __name__ == "__main__":
    main()
