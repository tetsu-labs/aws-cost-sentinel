import unittest
from unittest.mock import patch
from auto_plan import estimate_plan

def plan(typ, values, unknown=None):
    return {"resource_changes":[{"address":typ+".test","type":typ,"change":{"after":values,"after_unknown":unknown or {}}}]}

class ExtendedPlanTests(unittest.TestCase):
    @patch("auto_plan.lookup")
    def test_mysql(self,lookup):
        lookup.return_value={"monthly_usd":"20"}
        p=plan("aws_db_instance",{"instance_class":"db.t3.micro","engine":"mysql","multi_az":False})
        self.assertEqual(estimate_plan(None,"ap-northeast-1",p)["after_usd"],"20")
        lookup.assert_called_once_with(None,"ap-northeast-1","RDS MySQL","730","db.t3.micro")
    @patch("auto_plan.lookup")
    def test_unknown_multi_az(self,lookup):
        p=plan("aws_db_instance",{"instance_class":"db.t3.micro","engine":"mysql","multi_az":False},{"multi_az":True})
        self.assertEqual(len(estimate_plan(None,"ap-northeast-1",p)["unpriced_or_unknown"]),1)
        lookup.assert_not_called()
    @patch("auto_plan.lookup")
    def test_alb(self,lookup):
        lookup.return_value={"monthly_usd":"10"}
        self.assertEqual(estimate_plan(None,"ap-northeast-1",plan("aws_lb",{"load_balancer_type":"application"}))["after_usd"],"10")
    @patch("auto_plan.lookup")
    def test_nlb_excluded(self,lookup):
        self.assertEqual(len(estimate_plan(None,"ap-northeast-1",plan("aws_lb",{"load_balancer_type":"network"}))["unpriced_or_unknown"]),1)
        lookup.assert_not_called()
