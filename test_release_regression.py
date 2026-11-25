import unittest
from sentinel import number
from pricing_apply import quote

class ReleaseRegressionTests(unittest.TestCase):
    def test_malformed_numbers(self):
        for value in (None, "", "abc", True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                number(value)
    def test_mixed_dimensions(self):
        rows=[dict(sku="A",unit="Hrs",begin="0",end="Inf",usd="0.1"),
              dict(sku="A",unit="Hrs",begin="0",end="100",usd="0.2")]
        with self.assertRaises(ValueError):
            quote(rows,"A","Hrs",10)
