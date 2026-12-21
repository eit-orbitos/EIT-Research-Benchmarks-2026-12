"""Deterministic synthetic checks. No astronomical catalog is read."""
from contextlib import redirect_stderr
import csv
import io
import json
import math
from pathlib import Path
import tempfile
import unittest

from score_pairs import distance, evaluate, main


class PairTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.p, self.t, self.c, self.out = [root / x for x in ("p.csv", "t.csv", "c.csv", "a.json")]
        self.pred = [
            ["GroupID", "role", "target", "partner", "RA_R11_deg", "Dec_R11_deg",
             "RA_R10_deg", "Dec_R10_deg", "RA_mean_deg", "Dec_mean_deg"],
            [10, "T1", 5, 6, 30, 0, 31, 0, 30.5, 0],
            [10, "T2", 6, 5, 31, 0, 30, 0, 30.5, 0],
            [2, "T1", 7, 8, 270, 0, 267, 0, 269, 0],
            [2, "T2", 8, 7, 268, 0, 270, 0, 269, 0],
        ]
        self.truth = [["MatchID", "MatchRA", "MatchDec"], [8, 270, 0], [5, 30, 0],
                      [7, 268, 0], [6, 31, 0]]
        self.candidate = [["target", "RA_deg", "Dec_deg"], *self.truth[1:]]
        self.write(self.p, self.pred)
        self.write(self.t, self.truth)
        self.write(self.c, self.candidate)

    @staticmethod
    def write(file, rows):
        with file.open("w", newline="", encoding="utf8") as f:
            csv.writer(f).writerows(rows)

    def test_equator(self):
        s = evaluate(self.p, self.t)
        self.assertEqual((s["groups"], s["targets"]), (2, 4))
        self.assertEqual(list(s["pairs"]), ["2", "10"])
        self.assertAlmostEqual(s["median_observed_separation_arcsec"], 5400)
        for m in ("R10", "R11"):
            x = s["methods"][m]
            self.assertEqual((x["correct"], x["swapped"], x["ties"]), (1, 1, 0))
        self.assertAlmostEqual(s["pairs"]["10"]["methods"]["R11"]["swap_gain_arcsec"], 3600)
        self.assertAlmostEqual(s["pairs"]["2"]["methods"]["R11"]["swap_gain_arcsec"], -7200)
        self.assertAlmostEqual(s["methods"]["R11"]["mean_arcsec"], 3600)
        self.assertAlmostEqual(s["methods"]["R11"]["T_arcsec"], -1800)
        self.assertAlmostEqual(s["methods"]["R11"]["rmse_arcsec"], math.sqrt(0.5) * 7200)
        self.assertAlmostEqual(s["methods"]["R11"]["mean_abs_sep_error_arcsec"], 0)
        self.assertAlmostEqual(s["methods"]["R10"]["mean_abs_sep_error_arcsec"], 1800)
        self.assertAlmostEqual(s["methods"]["mean"]["mean_arcsec"], 2700)
        self.assertEqual(s["methods"]["mean"]["ties"], 2)
        self.assertEqual(s["methods"]["mean"]["T_arcsec"], 0)
        self.assertEqual(s["errors"]["5"]["R11"], 0)

    def test_angles(self):
        for x, y, answer in [
            ((0, 0), (0, 0), 0),
            ((359.75, 0), (0.25, 0), 1800),
            ((253, 90), (10, 90), 0),
            ((150, 90), (10, -90), 648000),
            ((0, 0), (180, 0), 648000),
            ((0, 0), (180-1.e-8, 0), 648000 - 3.6e-5),
            ((10, 0), (10, 1.e-9), 3.6e-6),
            ((1, 60), (181, 60), 216000),
        ]:
            self.assertAlmostEqual(distance(x, y), answer, delta=1e-8)
            self.assertEqual(distance(x, y), distance(y, x))

    def test_candidates_and_reordering(self):
        ref = evaluate(self.p, self.t)
        self.write(self.p, [self.pred[0], *self.pred[:0:-1]])
        self.write(self.t, [self.truth[0], *self.truth[:0:-1]])
        self.assertEqual(evaluate(self.p, self.t), ref)
        s = evaluate(self.p, self.t, self.c)
        self.assertEqual(s["methods"]["candidate"]["mean_arcsec"], 0)
        self.assertEqual(s["methods"]["candidate"]["correct"], 2)
        self.assertEqual(s["methods"]["candidate"]["within"]["1"], 4)
        self.assertTrue(all(s["methods"][m] == x for m, x in ref["methods"].items()))

    def test_invalid_forecasts(self):
        for i, j, value in [(2, 0, 3), (2, 1, "T1"), (2, 1, "C"), (4, 2, 6),
                            (1, 3, 7), (1, 4, 360), (2, 5, -91), (3, 6, "inf"),
                            (2, 7, "nan"), (4, 9, 10), (4, 2, "07"), (1, 4, ""),
                            (0, 1, "GroupID"), (0, 1, "unknown")]:
            with self.subTest(i=i, j=j, value=value):
                data = [r[:] for r in self.pred]
                data[i][j] = value
                self.write(self.p, data)
                with self.assertRaises(ValueError):
                    evaluate(self.p, self.t)
        for data in [[], self.pred[:1], self.pred[:-1], self.pred + [self.pred[1]],
                     self.pred + [[6, 7]], [r + ["MatchRA" if not i else 44]
                                            for i, r in enumerate(self.pred)]]:
            self.write(self.p, data)
            with self.assertRaises(ValueError):
                evaluate(self.p, self.t)

    def test_invalid_catalog_or_candidate(self):
        for file, original in [(self.t, self.truth), (self.c, self.candidate)]:
            for data in [original[:-1], original + [original[1]], original + [[9, 40, 0]],
                         original[:1] + [[7, -1, 20]] + original[2:]]:
                self.write(file, data)
                with self.assertRaises(ValueError):
                    evaluate(self.p, self.t, self.c)
            self.write(file, original)
        self.write(self.t, [r + ["role" if not i else "T1"] for i, r in enumerate(self.truth)])
        with self.assertRaises(ValueError):
            evaluate(self.p, self.t)

    def test_cli(self):
        args = [str(self.p), str(self.t), "--candidate", str(self.c), "--out", str(self.out)]
        self.assertEqual(main(args), 0)
        original = self.out.read_bytes()
        self.assertEqual(json.loads(original), evaluate(self.p, self.t, self.c))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
            main(args)
        self.assertEqual(stop.exception.code, 2)
        self.assertEqual(self.out.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
