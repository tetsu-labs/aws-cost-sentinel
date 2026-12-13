import unittest
from finops_report import comparison_csv, comparison_html

class ReportTests(unittest.TestCase):
    def test_csv_injection(self):
        self.assertIn("'=1+1",comparison_csv({"service":"=1+1"}))
    def test_html_escape(self):
        result = comparison_html({"service":"<script>alert(1)</script>"})
        self.assertNotIn("<script>",result)
        self.assertIn("&lt;script&gt;",result)
    def test_nested_fields(self):
        self.assertIn("normalization.usage_effect_usd,20",comparison_csv({"normalization":{"usage_effect_usd":20}}))
