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
