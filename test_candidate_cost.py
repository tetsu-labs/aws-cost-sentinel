import unittest
from unittest.mock import patch
from candidate_cost import price_candidates

class CandidateCostTests(unittest.TestCase):
    @patch("candidate_cost.resolve")
    def test_ebs(self,resolve):
        resolve.return_value={"monthly_usd":"5","sku":"demo"}
        rows=[dict(kind="EBS",id="vol-x",candidate=True,volume_type="gp3",size_gib=10)]
        self.assertEqual(price_candidates(None,"ap-northeast-1",rows)[0]["potential_usd"],"5")
        resolve.assert_called_once_with(None,"ap-northeast-1","EBS","gp3",10)
    @patch("candidate_cost.resolve")
    def test_non_candidate(self,resolve):
        self.assertEqual(price_candidates(None,"ap-northeast-1",[dict(candidate=False)]),[])
        resolve.assert_not_called()
    def test_rightsizing(self):
        result=price_candidates(None,"ap-northeast-1",[dict(kind="RDS",id="db-x",candidate=True)])
        self.assertIsNone(result[0]["potential_usd"])
    @patch("candidate_cost.lookup",side_effect=ValueError("ambiguous"))
    def test_ambiguous(self,lookup):
        result=price_candidates(None,"ap-northeast-1",[dict(kind="ALB",id="alb-x",candidate=True)])
        self.assertEqual(result[0]["status"],"unpriced")
