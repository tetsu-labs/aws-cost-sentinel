import unittest
from decimal import Decimal
from sentinel import estimate

class EstimateTests(unittest.TestCase):
    def test_savings(self):
        r = estimate([dict(service="EC2", meter="hours", monthly_units=100,
                           usd_per_unit="0.1", target_units=50)])
        self.assertEqual(r["totals"]["current_usd"], Decimal("10"))
        self.assertEqual(r["totals"]["savings_usd"], Decimal("5"))
    def test_no_change(self):
        r = estimate([dict(service="S3", meter="GB", monthly_units=10, usd_per_unit=1)])
        self.assertEqual(r["totals"]["savings_usd"], 0)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            estimate([dict(service="EC2", meter="hours", monthly_units=-1, usd_per_unit=1)])
    def test_empty(self):
        self.assertEqual(estimate([])["totals"]["current_usd"], 0)

if __name__ == "__main__":
    unittest.main()
