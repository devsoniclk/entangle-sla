import io, json, os, unittest
from contextlib import redirect_stdout
from entangle_sla.cli import main
from entangle_sla.core import evaluate, fidelity, load_log, lower_bound, validate_sla

EX = os.path.join(os.path.dirname(__file__), "..", "examples")
SLA = json.load(open(os.path.join(EX, "sla.json")))


def row(s, d, n=1):
    return {"zz_same": s * n, "zz_diff": d * n, "xx_same": s * n, "xx_diff": d * n, "yy_same": d * n, "yy_diff": s * n}


class T(unittest.TestCase):
    def test_perfect_bell(self):
        self.assertAlmostEqual(fidelity(row(100, 0))["f"], 1.0)
        self.assertAlmostEqual(fidelity(row(50, 50))["f"], 0.25)

    def test_bound_tightens_with_data(self):
        small, big = fidelity(row(95, 5)), fidelity(row(95, 5, 100))
        self.assertLess(lower_bound(small, 0.95), lower_bound(big, 0.95))
        self.assertLess(lower_bound(big, 0.95), big["f"])

    def test_evaluate_example(self):
        r = evaluate(SLA, load_log(os.path.join(EX, "log.csv")))
        bad = [w["window"] for w in r["detail"] if not w["ok"]]
        self.assertEqual(bad, ["2026-12-01T00:02Z", "2026-12-01T00:03Z"])
        self.assertFalse(r["compliant"]); self.assertEqual(r["credit_pct"], 5.0)

    def test_validate(self):
        self.assertEqual(validate_sla(SLA), [])
        self.assertTrue(validate_sla({**SLA, "min_fidelity": 0.1}))
        self.assertTrue(validate_sla({**SLA, "bogus": 1}))

    def test_cli(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["check", os.path.join(EX, "sla.json"), os.path.join(EX, "log.csv")]), 1)
            self.assertEqual(main(["validate", os.path.join(EX, "sla.json")]), 0)


if __name__ == "__main__":
    unittest.main()
