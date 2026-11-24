import unittest
from optimization import review, forecast
from terraform_compare import compare

class OptimizationTests(unittest.TestCase):
    def test_missing_coverage(self):
        self.assertEqual(review([dict(kind="EC2", id="x", monthly_usd=50, cpu_p95=1)]), [])
    def test_advisory(self):
        rows = review([dict(kind="EC2", id="x", monthly_usd=50, cpu_p95=1, observed_days=30)])
        self.assertEqual(rows[0]["action"], "manual_review")
    def test_forecast(self):
        self.assertTrue(forecast(60, 10, 30, 100)["over_budget"])
    def test_comparison(self):
        self.assertEqual(compare([], [])["delta_usd"], "0")
