import unittest
from datetime import date, timedelta
from billing_comparison import compare_cost

class FakeBilling:
    def __init__(self, estimated=False, missing=False):
        self.estimated, self.missing = estimated, missing
        self.calls = []
    def get_cost_and_usage(self, **args):
        self.calls.append(args)
        start = date.fromisoformat(args["TimePeriod"]["Start"])
        end = date.fromisoformat(args["TimePeriod"]["End"])
        amount = "10" if len(self.calls)==1 else "7"
        return {"ResultsByTime":[{"TimePeriod":{"Start":(start+timedelta(days=i)).isoformat()},
            "Estimated":self.estimated,"Total":{"UnblendedCost":{"Amount":amount,"Unit":"USD"}}}
            for i in range((end-start).days-int(self.missing))]}

class BillingComparisonTests(unittest.TestCase):
    def test_equal_windows(self):
        fake = FakeBilling()
        result = compare_cost(fake,"123","EC2","2025-01-15",3)
        self.assertEqual(result["observed_difference_usd"],"9")
        self.assertEqual(fake.calls[0]["Filter"],fake.calls[1]["Filter"])
    def test_missing_days(self):
        with self.assertRaises(ValueError):
            compare_cost(FakeBilling(missing=True),"123","EC2","2025-01-15",3)
    def test_estimated_days(self):
        with self.assertRaises(ValueError):
            compare_cost(FakeBilling(estimated=True),"123","EC2","2025-01-15",3)
    def test_future(self):
        with self.assertRaises(ValueError):
            compare_cost(FakeBilling(),"123","EC2",date.today().isoformat(),3)

    def test_usage_decomposition(self):
        from billing_comparison import normalize_usage
        from decimal import Decimal
        r = normalize_usage(100,60,100,80,"hours")
        self.assertEqual(Decimal(r["usage_effect_usd"]),20)
        self.assertEqual(Decimal(r["unit_cost_effect_usd"]),20)
        self.assertEqual(Decimal(r["observed_difference_usd"]),40)

    def test_usage_invalid(self):
        from billing_comparison import normalize_usage
        for args in [(100,60,0,80,"hours"),(100,60,100,80,""),(float("nan"),60,100,80,"hours")]:
            with self.assertRaises(ValueError):
                normalize_usage(*args)

    def test_automatic_usage(self):
        class UsageBilling(FakeBilling):
            def get_cost_and_usage(self, **args):
                page = super().get_cost_and_usage(**args)
                for p in page["ResultsByTime"]:
                    p["Total"]["UsageQuantity"] = {"Amount":"5","Unit":"Hrs"}
                return page
        fake = UsageBilling()
        result = compare_cost(fake,"123","EC2","2025-01-15",3,"BoxUsage")
        self.assertEqual(result["before_usage"],"15")
        self.assertEqual(result["normalization"]["usage_effect_usd"],"0")
        self.assertIn("UsageQuantity",fake.calls[0]["Metrics"])
        self.assertEqual(fake.calls[0]["Filter"]["And"][-1]["Dimensions"]["Key"],"USAGE_TYPE")

    def test_unknown_usage_unit(self):
        class Unknown(FakeBilling):
            def get_cost_and_usage(self, **args):
                page = super().get_cost_and_usage(**args)
                for p in page["ResultsByTime"]:
                    p["Total"]["UsageQuantity"] = {"Amount":"5","Unit":"N/A"}
                return page
        with self.assertRaises(ValueError):
            compare_cost(Unknown(),"123","EC2","2025-01-15",3,"BoxUsage")
