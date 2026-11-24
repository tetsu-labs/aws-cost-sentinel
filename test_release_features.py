import unittest
from unittest.mock import Mock
from decimal import Decimal
from resource_scan import metric_review
from plan_cost import cost_plan
from reporting import csv_report,yen

class ReleaseFeatures(unittest.TestCase):
    def test_no_metrics(self):
        cw=Mock()
        cw.get_metric_statistics.return_value={"Datapoints":[]}
        self.assertFalse(metric_review(cw,"AWS/RDS","CPUUtilization",[],1)["candidate"])
    def test_plan_cost(self):
        p={"resource_changes":[{"address":"aws_instance.x","type":"aws_instance","change":{"after":{"instance_type":"t3.micro"}}}]}
        r=cost_plan(p,{("aws_instance","t3.micro","hours"):"0.1"})
        self.assertEqual(Decimal(r["after_usd"]),Decimal(73))
        self.assertFalse(r["complete"])
    def test_unknown_rate(self):
        p={"resource_changes":[{"address":"aws_nat_gateway.x","type":"aws_nat_gateway","change":{"after":{}}}]}
        self.assertEqual(len(cost_plan(p,{})["unpriced_or_unknown"]),1)
    def test_currency(self):
        self.assertEqual(yen(Decimal("2"),150),"300")
    def test_csv_injection(self):
        self.assertIn("'=1+1",csv_report([dict(service="=1+1",meter="h",current_usd=1,proposed_usd=1,savings_usd=0)]))
