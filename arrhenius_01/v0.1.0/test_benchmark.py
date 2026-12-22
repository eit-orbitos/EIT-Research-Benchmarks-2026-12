"""Regression, transformation and rejection tests for EIT Arrhenius 01."""
import copy
import json
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import benchmark as b
import oracle

ROWS = b.read_fixture()
T = [float(row["temp_K"]) for row in ROWS]
I = [float(row["article_nA"]) for row in ROWS]
REF = b.load(b.ROOT / "expected.json")


class Regression(unittest.TestCase):
    def test_oracle(self):
        self.assertEqual(oracle.calculate(oracle.read_inputs(b.ROOT / "inputs.csv")), REF)

    def test_binary64(self):
        self.assertEqual(b.score(b.compute(ROWS), REF), [])

    def test_analytic_energy(self):
        series = [math.exp(18 - 0.36 / (b.KB*t)) for t in T]
        fit = b.fit(T, series)
        self.assertAlmostEqual(fit["energy_eV"], 0.36, places=12)
        self.assertAlmostEqual(fit["r2"], 1.0, places=12)
        self.assertAlmostEqual(fit["intercept"], 18, places=12)

    def test_order(self):
        self.assertEqual(b.score(b.compute(ROWS[::-1]), REF), [])

    def test_units(self):
        one, two = b.fit(T, I), b.fit(T, [v*1e-9 for v in I])
        self.assertAlmostEqual(one["energy_eV"], two["energy_eV"], places=12)
        self.assertAlmostEqual(two["intercept"]-one["intercept"], math.log(1e-9), places=12)

    def test_equal_display_distinct_fit(self):
        fits = b.compute(ROWS)["fits"]
        self.assertEqual({format(r["energy_eV"], ".2f") for r in fits.values()}, {"0.41"})
        self.assertEqual(len({r["energy_eV"] for r in fits.values()}), 5)

    def test_log_precision(self):
        self.assertEqual([b.log_matches(ROWS, name + "_nA")
                          for name in ("review", "article", "source_mean")], [5, 0, 0])

    def test_printed_means(self):
        for row in ROWS:
            places = len(row["article_nA"].split(".")[1])
            self.assertEqual(round(float(row["source_mean_nA"]), places), float(row["article_nA"]))


class Rejection(unittest.TestCase):
    def test_invalid_inputs(self):
        for t, i in [(T, I[1:]), (T[:2], I[:2]), ([0]+T[1:], I), (T, [0]+I[1:]),
                     (T, [-1]+I[1:]), ([math.inf]+T[1:], I), (T, [math.nan]+I[1:]),
                     ([T[1]]+T[1:], I), (T, [3]*5)]:
            with self.subTest(t=t, i=i), self.assertRaises(ValueError):
                b.fit(t, i)

    def test_input_digest(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "altered.csv"
            path.write_bytes((b.ROOT/"inputs.csv").read_bytes().replace(b"637.66", b"637.67"))
            with self.assertRaises(ValueError):
                b.read_fixture(path)

    def test_wrong_implementations(self):
        for case in ("early_rounding", "wrong_baseline", "meV_as_eV", "sign",
                     "report_only", "substitute_mean", "swap", "log10", "missing", "extra"):
            c = copy.deepcopy(REF)
            fits, change = c["fits"], c["change"]
            if case == "early_rounding":
                fits["article"] = fits["article_5dp"]
            elif case == "wrong_baseline":
                change["decrease_percent"] *= fits["review"]["energy_eV"]/fits["article"]["energy_eV"]
            elif case == "meV_as_eV":
                change["decrease_meV"] /= 1000
            elif case == "sign":
                change["decrease_percent"] *= -1
            elif case == "report_only":
                for fit in fits.values():
                    fit["energy_eV"] = 0.41
            elif case == "substitute_mean":
                fits["article"] = fits["source_mean"]
            elif case == "swap":
                fits["article"], fits["review"] = fits["review"], fits["article"]
            elif case == "log10":
                fits["review"]["slope_K"] /= math.log(10)
            elif case == "missing":
                del fits["article"]["r2"]
            elif case == "extra":
                c["other"] = 0.41
            with self.subTest(case=case):
                self.assertTrue(b.score(c, REF))

    def test_bad_types(self):
        for value in (True, None, "0.41", math.nan, math.inf, 10**500):
            candidate = copy.deepcopy(REF)
            candidate["change"]["decrease_meV"] = value
            self.assertTrue(b.score(candidate, REF))

    def test_duplicate_field(self):
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":1}', object_pairs_hook=b.unique_object)


if __name__ == "__main__":
    unittest.main()
