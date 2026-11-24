import unittest
from unittest.mock import patch
from auto_plan import estimate_plan

class EbsPlanTests(unittest.TestCase):
    @patch("auto_plan.resolve")
    def test_explicit_type(self,resolve):
        resolve.return_value={"monthly_usd":"1"}
        plan={"resource_changes":[{"address":"aws_ebs_volume.x","type":"aws_ebs_volume","change":{"after":{"size":10,"type":"gp3"}}}]}
        self.assertEqual(estimate_plan(None,"ap-northeast-1",plan)["after_usd"],"1")
        resolve.assert_called_once_with(None,"ap-northeast-1","EBS","gp3","10")
    @patch("auto_plan.resolve")
    def test_unknown_type(self,resolve):
        plan={"resource_changes":[{"address":"aws_ebs_volume.x","type":"aws_ebs_volume","change":{"after":{"size":10,"type":"gp3"},"after_unknown":{"type":True}}}]}
        self.assertEqual(len(estimate_plan(None,"ap-northeast-1",plan)["unpriced_or_unknown"]),1)
        resolve.assert_not_called()
