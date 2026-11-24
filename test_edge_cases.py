import unittest
from decimal import Decimal, InvalidOperation
from sentinel import estimate
from optimization import forecast
from plan_parser import parse_plan

class EdgeCases(unittest.TestCase):
    def test_nonfinite(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                estimate([dict(service="EC2",meter="hours",monthly_units=value,usd_per_unit=1)])
    def test_cost_increase(self):
        row=dict(service="EC2",meter="hours",monthly_units=10,usd_per_unit="0.1",target_units=20)
        self.assertEqual(estimate([row])["totals"]["savings_usd"],Decimal("-1"))
    def test_zero_days(self):
        with self.assertRaises(ValueError):
            forecast(10,0,30,100)
    def test_elapsed_exceeds_month(self):
        with self.assertRaises(ValueError):
            forecast(10,31,30,100)
    def test_unsupported_plan(self):
        plan={"resource_changes":[{"address":"aws_s3_bucket.x","type":"aws_s3_bucket","change":{"after":{}}}]}
        self.assertEqual(len(parse_plan(plan)["unpriced_or_unknown"]),1)
    def test_deleted_volume(self):
        plan={"resource_changes":[{"address":"aws_ebs_volume.x","type":"aws_ebs_volume","change":{"before":{"size":10},"after":None}}]}
        self.assertEqual([r["side"] for r in parse_plan(plan)["rows"]],["before"])
