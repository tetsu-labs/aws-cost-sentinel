import unittest
from unittest.mock import Mock
from datetime import datetime,timezone,timedelta
from cloudwatch_scan import scan_ec2
from plan_parser import parse_plan

class ScanPlanTests(unittest.TestCase):
    def test_missing_metrics(self):
        ec2,cw=Mock(),Mock()
        ec2.get_paginator.return_value.paginate.return_value=[{"Reservations":[{"Instances":[{"InstanceId":"i-test","InstanceType":"t3.micro"}]}]}]
        cw.get_metric_statistics.return_value={"Datapoints":[]}
        self.assertFalse(scan_ec2(ec2,cw)[0]["candidate"])
    def test_complete_metrics(self):
        ec2,cw=Mock(),Mock()
        ec2.get_paginator.return_value.paginate.return_value=[{"Reservations":[{"Instances":[{"InstanceId":"i-test","InstanceType":"t3.micro"}]}]}]
        now=datetime(2026,11,24,tzinfo=timezone.utc)
        cw.get_metric_statistics.return_value={"Datapoints":[{"Timestamp":now-timedelta(days=i),"Maximum":5} for i in range(1,31)]}
        self.assertTrue(scan_ec2(ec2,cw,now)[0]["candidate"])
    def test_plan(self):
        p={"resource_changes":[{"address":"aws_ebs_volume.x","type":"aws_ebs_volume","change":{"before":{"size":10},"after":{"size":20}}}]}
        self.assertEqual(parse_plan(p)["rows"][1]["quantity"],"20")
    def test_unknown(self):
        p={"resource_changes":[{"address":"aws_instance.x","type":"aws_instance","change":{"after":{},"after_unknown":{"instance_type":True}}}]}
        self.assertEqual(len(parse_plan(p)["unpriced_or_unknown"]),1)
