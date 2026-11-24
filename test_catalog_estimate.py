import unittest
from unittest.mock import patch
from decimal import Decimal
from catalog_estimate import resolve
from savings import scenario

class CatalogTests(unittest.TestCase):
    @patch("catalog_estimate.prices")
    def test_ec2(self,p):
        p.return_value=[dict(sku="A",unit="Hrs",begin="0",end="Inf",usd="0.1")]
        result=resolve(None,"ap-northeast-1","EC2","t3.micro",730)
        self.assertEqual(Decimal(result["monthly_usd"]),Decimal(73))
        self.assertEqual(p.call_args.args[2],"ap-northeast-1")
    @patch("catalog_estimate.prices")
    def test_ambiguity(self,p):
        p.return_value=[dict(sku="A",unit="Hrs",begin="0",end="Inf",usd="0.1")]*2
        with self.assertRaises(ValueError):
            resolve(None,"ap-northeast-1","EC2","t3.micro",730)
    @patch("catalog_estimate.prices")
    def test_tier_rejected(self,p):
        p.return_value=[dict(sku="A",unit="GB-Mo",begin="0",end="100",usd="0.1")]
        with self.assertRaises(ValueError):
            resolve(None,"ap-northeast-1","EBS","gp3",10)
    def test_net_savings(self):
        self.assertEqual(Decimal(scenario(100,50,"0.1",2)["net_monthly_savings_usd"]),Decimal(3))
    def test_cost_increase(self):
        self.assertEqual(Decimal(scenario(10,20,1)["net_monthly_savings_usd"]),Decimal(-10))
