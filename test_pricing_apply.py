import unittest
from pricing_apply import quote
class QuoteTests(unittest.TestCase):
    def setUp(self):
        self.row=dict(sku="A",unit="Hrs",begin="0",end="Inf",usd="0.1")
    def test_quote(self):
        self.assertEqual(quote([self.row],"A","Hrs",730)["monthly_usd"],"73.0")
    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            quote([self.row,self.row],"A","Hrs",730)
    def test_tier(self):
        with self.assertRaises(ValueError):
            quote([{**self.row,"end":"100"}],"A","Hrs",730)
    def test_wrong_unit(self):
        with self.assertRaises(ValueError):
            quote([self.row],"A","GB",730)
