import unittest
from decimal import Decimal
from unittest.mock import patch
from extended_catalog import tier_cost,lookup
from auto_plan import estimate_plan

def row(begin,end,usd,sku="x",unit="GB-Mo"):
    return dict(begin=begin,end=end,usd=usd,sku=sku,unit=unit)

class ExtendedTests(unittest.TestCase):
    def test_tiers(self):
        self.assertEqual(Decimal(tier_cost([row("0","10","2"),row("10","Inf","1")],15,"GB-Mo")["monthly_usd"]),25)
    def test_gap(self):
        with self.assertRaises(ValueError):
            tier_cost([row("0","10","2"),row("11","Inf","1")],5,"GB-Mo")
    def test_sku(self):
        with self.assertRaises(ValueError):
            tier_cost([row("0","Inf","2"),row("0","Inf","1","y")],5,"GB-Mo")
    def test_no_tail(self):
        with self.assertRaises(ValueError):
            tier_cost([row("0","10","2")],5,"GB-Mo")
    @patch("extended_catalog.prices")
    def test_s3(self,p):
        p.return_value=[row("0","Inf","1")]
        self.assertEqual(lookup(None,"ap-northeast-1","S3 Standard",5)["monthly_usd"],"5")
    def test_plan_unconfirmed(self):
        plan={"resource_changes":[{"address":"aws_instance.x","type":"aws_instance","change":{"after":{"instance_type":"t3.micro"}}}]}
        result=estimate_plan(None,"ap-northeast-1",plan)
        self.assertFalse(result["complete"])
        self.assertEqual(len(result["unpriced_or_unknown"]),1)
