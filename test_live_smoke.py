import unittest
from unittest.mock import patch
from live_smoke import run_pricing

class LiveSmokeTests(unittest.TestCase):
    @patch("live_smoke.resolve")
    def test_success(self, resolve):
        resolve.return_value={"sku":"example","unit":"Hrs","usd_per_unit":"0.1"}
        result=run_pricing(None,["ap-northeast-1","ap-northeast-3"])
        self.assertEqual(len(result),4)
        self.assertTrue(all(r["status"]=="ok" for r in result))
    @patch("live_smoke.resolve",side_effect=ValueError("private details"))
    def test_redacted_failure(self, resolve):
        result=run_pricing(None,["ap-northeast-1"])
        self.assertEqual(result[0]["error_type"],"ValueError")
        self.assertNotIn("private details",str(result))
