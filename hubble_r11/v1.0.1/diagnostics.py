"""Describe reference caps, directional gains and label swaps after catalog reveal.

Python 3.9+, standard library only. Run in the release folder, or pass the
three CSV paths in order. The angle at the reference mean requires the actual
target and cannot serve as a forecast feature. No predictions are changed.
"""
import argparse
import csv
import math
import re
import statistics
from collections import Counter
from pathlib import Path

BASE = ("R11", "R10", "mean")
RAD = math.pi / 648000.0  # radians per arcsecond
EPS = 1e-6  # arcseconds, numerical tolerance for descriptive classifications


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(path, fields, exact=False):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        header = next(reader, [])
        require(all(h and h == h.strip() for h in header)
                and len(set(h.casefold() for h in header)) == len(header)
                and set(fields) <= set(header) and (not exact or len(fields) == len(header)),
                f"{path}: invalid header")
        for values in reader:
            require(len(values) == len(header), f"{path}: malformed row {reader.line_num}")
            row = dict(zip(header, values))
            for key in ("GroupID", "MatchID", "target", "partner"):
                if key in fields:
                    require(re.fullmatch(r"[1-9][0-9]*", row[key]),
                            f"{path}: invalid {key} on row {reader.line_num}")
            yield row


def sky(ra, dec):
    a, d = float(ra), float(dec)
    require(0 <= a < 360 and -90 <= d <= 90, "RA or Dec outside degree range")
    a, d = math.radians(a), math.radians(d)
    return (math.cos(a) * math.cos(d), math.sin(a) * math.cos(d), math.sin(d))


def dot(a, b):
    return math.fsum(x * y for x, y in zip(a, b))


def unit(a):
    length = math.hypot(*a)
    require(length > 1e-12, "Direction undefined for a vanishing vector sum")
    return tuple(x / length for x in a)


def distance(a, b):
    # Chord and complementary chord preserve accuracy near 0 and pi.
    return 2 * math.atan2(math.dist(a, b), math.hypot(*(x + y for x, y in zip(a, b)))) / RAD


def cap(anchors):
    require(len(anchors) == 4, "Each field needs four references")
    c = unit(tuple(map(math.fsum, zip(*anchors))))
    return c, max(distance(c, a) for a in anchors)


def tangent(c, x):
    k = dot(c, x)
    return unit(tuple(a - k * b for a, b in zip(x, c)))


def diagnose(c, radius, x, p):
    """All distances are in arcseconds. Direction uses the spherical angle at c."""
    b, h, e = distance(c, x), distance(c, p), distance(x, p)
    gain = b - e
    require(abs(gain) <= h + EPS, "Reverse triangle bound failed")
    # For any forecast constrained to the reference cap, the smallest
    # achievable error is max(0,b-r); the maximal gain is min(b,r).
    cosine = threshold = phi = None
    if min(b, h, 648000 - b, 648000 - h) > EPS:
        cosine = max(-1.0, min(1.0, dot(tangent(c, x), tangent(c, p))))
        phi = math.degrees(math.acos(cosine))
        threshold = math.cos(b * RAD) * math.tan(h * RAD / 2) / math.sin(b * RAD)
    # Use measured arc differences for decisions to avoid comparing large
    # or nearly equal trigonometric ratios. h=0 is always a tie.
    outcome = "tie" if abs(gain) <= EPS else "better" if gain > 0 else "worse"
    if cosine is None:
        direction = "undefined"
    elif cosine <= 0:
        direction = "nonpositive"
    else:
        direction = "positive"
    return dict(radius_arcsec=radius, target_radius_arcsec=b, forecast_step_arcsec=h,
                target_outside=int(b > radius + EPS), forecast_outside=int(h > radius + EPS),
                cap_error_floor_arcsec=max(0.0, b-radius), cap_gain_ceiling_arcsec=min(b, radius),
                error_arcsec=e, gain_vs_mean_arcsec=gain, outcome=outcome,
                phi_deg=phi, cos_phi=cosine, gain_threshold=threshold, direction=direction)


def assignment(x, y, p, q):
    """Positive gain means the original order gives a smaller mean error."""
    gain = (distance(x, q) + distance(y, p) - (distance(x, p) + distance(y, q))) / 2
    verdict = "tie" if abs(gain) <= EPS else "correct" if gain > 0 else "swapped"
    return gain, verdict


def load(predictions, truth, anchors, candidate=None):
    groups, forecasts, partners, actual = {}, {}, {}, {}
    fields = ["GroupID", "role", "target", "partner"]
    fields.extend(f"{axis}_{m}_deg" for m in BASE for axis in ("RA", "Dec"))
    for r in records(predictions, fields):
        g, role, i = r["GroupID"], r["role"], r["target"]
        pair = groups.setdefault(g, {})
        require(role in ("T1", "T2") and role not in pair and i not in forecasts,
                f"Duplicate ID or invalid role in field {g}")
        pair[role], partners[i] = i, r["partner"]
        forecasts[i] = {m: sky(r[f"RA_{m}_deg"], r[f"Dec_{m}_deg"]) for m in BASE}
    require(groups, "Empty panel")
    for g, pair in groups.items():
        require(len(pair) == 2 and partners[pair["T1"]] == pair["T2"]
                and partners[pair["T2"]] == pair["T1"], f"Incomplete or inconsistent pair {g}")
    if candidate is not None:
        for r in records(candidate, ["target", "RA_deg", "Dec_deg"], exact=True):
            i = r["target"]
            require(i in forecasts and "candidate" not in forecasts[i], f"Unexpected candidate {i}")
            forecasts[i]["candidate"] = sky(r["RA_deg"], r["Dec_deg"])
        require(all("candidate" in p for p in forecasts.values()), "Incomplete candidate panel")
    catalog = ["GroupID", "MatchID", "MatchRA", "MatchDec"]
    for r in records(truth, catalog + ["role"]):
        g, i = r["GroupID"], r["MatchID"]
        require(i not in actual and groups.get(g, {}).get(r["role"]) == i,
                f"Duplicate or mismatched target {i}")
        actual[i] = sky(r["MatchRA"], r["MatchDec"])
    require(actual.keys() == forecasts.keys(), "Incomplete target catalog")
    references = {g: [] for g in groups}
    seen = set(actual)
    for r in records(anchors, catalog):
        g, i = r["GroupID"], r["MatchID"]
        require(i not in seen and g in groups, f"Unexpected or repeated reference {i}")
        seen.add(i)
        references[g].append(sky(r["MatchRA"], r["MatchDec"]))
    return groups, forecasts, actual, references


def evaluate(predictions, truth, anchors, candidate=None):
    groups, forecasts, actual, references = load(predictions, truth, anchors, candidate)
    rows = []
    for g in sorted(groups, key=int):
        c, r = cap(references[g])
        a, b = groups[g]["T1"], groups[g]["T2"]
        for i in (a, b):
            require(distance(c, forecasts[i]["mean"]) <= EPS, f"Reference mean mismatch in {g}")
            forecasts[i]["mean"] = c
        for method in forecasts[a]:
            gain, verdict = assignment(actual[a], actual[b], forecasts[a][method], forecasts[b][method])
            for role, i in (("T1", a), ("T2", b)):
                rows.append(dict(GroupID=g, role=role, target=i, method=method,
                                 **diagnose(c, r, actual[i], forecasts[i][method]),
                                 pair_swap_gain_arcsec=gain, pair_verdict=verdict))
    return rows


def summary(rows):
    panel = [r for r in rows if r["method"] == "mean"]
    outside = [r for r in panel if r["target_outside"]]
    fields = len(panel) // 2
    yield f"{fields} fields, {len(panel)} targets, {4 * fields} references. Post-reveal diagnostics."
    yield (f"Outside cap: {len(outside)} targets in {len(set(r['GroupID'] for r in outside))} fields. "
           f"Mean error floor for a cap-constrained forecast: "
           f"{statistics.fmean(r['cap_error_floor_arcsec'] for r in panel):.3f} arcsec.")
    for method in dict.fromkeys(r["method"] for r in rows):
        subset = [r for r in rows if r["method"] == method]
        counts = Counter(r["outcome"] for r in subset)
        directions = Counter(r["direction"] for r in subset)
        order = Counter(r["pair_verdict"] for r in subset if r["role"] == "T1")
        yield (f"{method}: gain vs mean {statistics.fmean(r['gain_vs_mean_arcsec'] for r in subset):+.3f} "
               f"arcsec, better/worse/tied {counts['better']}/{counts['worse']}/{counts['tie']}, "
               f"direction +/nonpositive/undefined "
               f"{directions['positive']}/{directions['nonpositive']}/{directions['undefined']}, "
               f"outside {sum(r['forecast_outside'] for r in subset)}, "
               f"pairs correct/swapped/tied {order['correct']}/{order['swapped']}/{order['tie']}.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("predictions", "truth", "anchors"):
        parser.add_argument(name, nargs="?", default=name + ".csv", help=f"Default {name}.csv")
    parser.add_argument("--candidate", help="Additional target,RA_deg,Dec_deg forecasts CSV")
    parser.add_argument("--out", help="New per-target per-method diagnostic CSV, never overwrite")
    args = parser.parse_args(argv)
    try:
        rows = evaluate(args.predictions, args.truth, args.anchors, args.candidate)
        if args.out:
            with Path(args.out).open("x", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        print(*summary(rows), sep="\n")
    except (ValueError, OSError, csv.Error, OverflowError) as err:
        parser.error(str(err))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
