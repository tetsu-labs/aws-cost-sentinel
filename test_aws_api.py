import json
import unittest
from unittest.mock import Mock
from aws_api import prices, billing

class AdapterTests(unittest.TestCase):
    def test_pricing(self):
        c = Mock()
        item = {"product":{"sku":"example"},"terms":{"OnDemand":{"t":{"priceDimensions":{"d":{"unit":"Hrs","pricePerUnit":{"USD":"0.1"},"beginRange":"0","endRange":"Inf","description":"demo"}}}}}}
        c.get_paginator.return_value.paginate.return_value = [{"PriceList":[json.dumps(item)]}]
        self.assertEqual(prices(c,"AmazonEC2","ap-northeast-1",{"instanceType":"t3.micro"})[0]["usd"],"0.1")
    def test_billing_pagination(self):
        c = Mock()
        c.get_cost_and_usage.side_effect = [{"ResultsByTime":[],"NextPageToken":"next"},{"ResultsByTime":[]}]
        self.assertEqual(billing(c,"2026-10-01","2026-11-01"),[])
        self.assertEqual(c.get_cost_and_usage.call_args.kwargs["NextPageToken"],"next")
