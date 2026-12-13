import tempfile
import unittest
from pathlib import Path
from finops_history import recommendations, save_scan, history, record_status, status_events

class Fake:
    def get(self, **kwargs):
        if kwargs:
            return {"items": [{"instanceArn":"b","recommendationOptions":[]}]}
        return {"items":[{"instanceArn":"a","recommendationOptions":[{"rank":1},{"rank":2}]}],"nextToken":"next"}

class FinopsTests(unittest.TestCase):
    def test_pagination_and_empty_options(self):
        rows = recommendations(Fake(), "get", "items")
        self.assertEqual([r["arn"] for r in rows], ["a","a","b"])

    def test_errors(self):
        class Bad:
            def get(self, **kwargs):
                return {"errors":[{"code":"Denied"}]}
        with self.assertRaises(RuntimeError):
            recommendations(Bad(), "get", "items")

    def test_history_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"history.db"
            self.assertFalse(save_scan(p,"1","r","EC2",[{"arn":"a"},{"arn":"a"}])["baseline_exists"])
            self.assertEqual(history(p,"1","r","EC2")[0]["recommendations"],1)
            self.assertFalse(save_scan(p,"2","r","EC2",[])["baseline_exists"])
            self.assertEqual(save_scan(p,"1","r","EC2",[{"arn":"b"}])["not_observed"],["a"])
            self.assertEqual(len(history(p,"1","r","EC2")),2)

    def test_status_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"history.db"
            record_status(p,"1","r","EC2","a","reviewing")
            record_status(p,"1","r","EC2","a","implemented")
            self.assertEqual([x["status"] for x in status_events(p,"1","r","EC2")],["implemented","reviewing"])
            self.assertEqual(status_events(p,"2","r","EC2"),[])
            with self.assertRaises(ValueError):
                record_status(p,"1","r","EC2","a","invalid")
