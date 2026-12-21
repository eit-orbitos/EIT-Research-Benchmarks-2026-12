"""Run beside the three public CSV tables with python -m unittest test_diagnostics."""
import contextlib
import csv
import io
import math
import random
import statistics
import tempfile
import unittest
from pathlib import Path

import diagnostics as d

FILES = tuple(Path(__file__).resolve().parent / name for name in
              ("predictions.csv", "truth.csv", "anchors.csv"))


class Geometry(unittest.TestCase):
    def test_degenerate_angles(self):
        c, x, a = d.sky(0, 0), d.sky(1, 0), d.sky(180, 0)
        for target, p in [(x, c), (c, x), (x, a), (a, x), (a, a)]:
            row = d.diagnose(c, 3600, target, p)
            self.assertIsNone(row["cos_phi"])
            self.assertIsNone(row["gain_threshold"])
            self.assertEqual(row["direction"], "undefined")
        self.assertEqual(d.diagnose(c, 3600, x, c)["outcome"], "tie")
        self.assertEqual(d.diagnose(c, 3600, x, x)["target_outside"], 0)
        self.assertAlmostEqual(d.distance(c, a), 648000)
        self.assertAlmostEqual(d.distance(d.sky(0, 90), d.sky(79, 90)), 0)
        self.assertAlmostEqual(d.distance(d.sky(359, 0), d.sky(1, 0)), 7200)

    def test_cap_and_order(self):
        c = d.sky(0, 0)
        a, b = d.sky(1, 0), d.sky(359, 0)
        avg, r = d.cap([a, b, d.sky(0, 1), d.sky(0, -1)])
        self.assertAlmostEqual(r, 3600)
        self.assertAlmostEqual(d.distance(c, avg), 0)
        for invalid in [[a, b, c], [c, d.sky(180, 0)] * 2]:
            with self.assertRaises(ValueError):
                d.cap(invalid)
        x = d.sky(3, 0)
        for p, expected in [(a, "better"), (b, "worse"), (d.sky(6, 0), "tie")]:
            row = d.diagnose(c, r, x, p)
            self.assertEqual(row["outcome"], expected)
            self.assertEqual(row["target_outside"], 1)
            self.assertAlmostEqual(row["cap_error_floor_arcsec"], 7200)
            self.assertAlmostEqual(row["cap_gain_ceiling_arcsec"], 3600)
        self.assertEqual(d.assignment(a, b, a, b)[1], "correct")
        self.assertEqual(d.assignment(a, b, b, a)[1], "swapped")
        self.assertEqual(d.assignment(a, b, c, c)[1], "tie")
        self.assertEqual(d.assignment(a, b, d.sky(0, 1), d.sky(0, -2))[1], "tie")

    def test_spherical_gain_identity(self):
        rng = random.Random(11128)
        def sample():
            return d.sky(360 * rng.random(), math.degrees(math.asin(rng.uniform(-1, 1))))
        for _ in range(1000):
            c, x, p = sample(), sample(), sample()
            row = d.diagnose(c, rng.uniform(0, 648000), x, p)
            self.assertEqual(row["cos_phi"] > row["gain_threshold"], row["outcome"] == "better")
            if not row["forecast_outside"]:
                self.assertGreaterEqual(row["error_arcsec"] + d.EPS, row["cap_error_floor_arcsec"])
                self.assertLessEqual(row["gain_vs_mean_arcsec"], row["cap_gain_ceiling_arcsec"] + d.EPS)


class Panel(unittest.TestCase):
    def test_frozen_panel(self):
        rows = d.evaluate(*FILES)
        self.assertEqual(len(rows), 168)
        specs = {"R11": (20, 36, 25, 15, 13, -10.07446),
                 "R10": (25, 31, 26, 16, 12, -1.57097),
                 "mean": (0, 0, 0, 0, 0, 0.0)}
        for method, (better, worse, away, wins, swaps, gain) in specs.items():
            panel = [r for r in rows if r["method"] == method]
            self.assertEqual(len(panel), 56)
            outside = [r for r in panel if r["target_outside"]]
            self.assertEqual(len(outside), 20)
            self.assertEqual(len({r["GroupID"] for r in outside}), 14)
            self.assertFalse(any(r["forecast_outside"] for r in panel))
            self.assertEqual(sum(r["outcome"] == "better" for r in panel), better)
            self.assertEqual(sum(r["outcome"] == "worse" for r in panel), worse)
            self.assertEqual(sum(r["direction"] == "nonpositive" for r in panel), away)
            self.assertEqual(sum(r["pair_verdict"] == "correct" for r in panel), 2 * wins)
            self.assertEqual(sum(r["pair_verdict"] == "swapped" for r in panel), 2 * swaps)
            self.assertAlmostEqual(statistics.fmean(r["gain_vs_mean_arcsec"] for r in panel),
                                   gain, delta=0.0001)
            self.assertAlmostEqual(statistics.fmean(r["cap_error_floor_arcsec"] for r in panel),
                                   37.097, delta=0.00051)
            for row in panel:
                if method == "mean":
                    self.assertIsNone(row["phi_deg"])
                else:
                    self.assertEqual(row["cos_phi"] > row["gain_threshold"], row["outcome"] == "better")

    def test_input_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder) / "sample.csv"
            for i, table in enumerate(FILES):
                lines = table.read_text(encoding="utf8").splitlines()
                for changed in (lines[:-1], lines + [lines[1]], lines[:1] + [lines[1] + ",bad"]):
                    tmp.write_text("\n".join(changed), encoding="utf8")
                    files = list(FILES)
                    files[i] = tmp
                    with self.assertRaises(ValueError):
                        d.evaluate(*files)
            for a, b in [(360, 10), ("nan", 0), (0, "inf"), (0, -91)]:
                with self.assertRaises(ValueError):
                    d.sky(a, b)

    def test_candidate_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "details.csv"
            candidate = Path(folder) / "example.csv"
            with candidate.open("w", newline="") as f, FILES[0].open() as src:
                writer = csv.writer(f)
                writer.writerow(["target", "RA_deg", "Dec_deg"])
                for r in reversed(list(csv.DictReader(src))):
                    writer.writerow([r["target"], r["RA_R11_deg"], r["Dec_R11_deg"]])
            args = list(map(str, FILES)) + ["--out", str(out), "--candidate", str(candidate)]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(d.main(args), 0)
            with out.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 224)
            def subset(method):
                return [r["error_arcsec"] for r in rows if r["method"] == method]
            self.assertEqual(subset("candidate"), subset("R11"))
            snapshot = out.read_bytes()
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                d.main(args)
            self.assertEqual(snapshot, out.read_bytes())
            with self.assertRaises(ValueError):
                d.evaluate(*FILES, candidate=FILES[0])


if __name__ == "__main__":
    unittest.main()
