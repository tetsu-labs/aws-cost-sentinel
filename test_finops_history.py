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

    def test_savings_rank_and_coverage(self):
        from finops_history import savings_summary
        def row(arn, rank, value, currency="USD"):
            return {"arn":arn,"rank":rank,"estimated_monthly_savings":{"currency":currency,"value":value}}
        rows = [row("a",1,10),row("a",2,99),row("b",1,20),row("b",1,20),row("c",1,30,"JPY"),row("d",1,float("nan"))]
        self.assertEqual(savings_summary(rows),{"estimated_usd":10.0,"priced_resources":1,"total_resources":4})
        self.assertIsNone(savings_summary([])["estimated_usd"])

    def test_ecs_and_rds(self):
        class FakeServices:
            def get(self, **kwargs):
                return {"items":[{"serviceArn":"ecs","serviceRecommendationOptions":[{"rank":1,"cpu":512}]},
                                 {"resourceArn":"rds","instanceRecommendationOptions":[{"rank":1,"dbInstanceClass":"db.t4g.small"}]}]}
        rows = recommendations(FakeServices(),"get","items")
        self.assertEqual([r["target"] for r in rows],[512,"db.t4g.small"])

    def test_scope_and_missing_result(self):
        class Scoped:
            def get(self, **kwargs):
                self.args = kwargs
                return {"items":[{"instanceArn":"arn:aws:ec2:ap-northeast-1:123:instance/i-1"}]}
        fake = Scoped()
        self.assertEqual(len(recommendations(fake,"get","items","123","ap-northeast-1")),1)
        self.assertEqual(fake.args["accountIds"],["123"])
        with self.assertRaises(ValueError):
            recommendations(fake,"get","items","456","ap-northeast-1")
        with self.assertRaises(ValueError):
            recommendations(fake,"get","items","123","us-east-1")
        with self.assertRaises(ValueError):
            recommendations(fake,"get","wrong")

    @unittest.skipUnless(__import__("os").name == "posix", "POSIX permissions")
    def test_database_permissions(self):
        import stat
        from finops_history import database
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"history.db"
            with database(p):
                pass
            self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o600)
            p.chmod(0o644)
            with self.assertRaises(ValueError):
                with database(p):
                    pass
            p.chmod(0o600)
            link = Path(tmp)/"linked.db"
            link.symlink_to(p)
            with self.assertRaises(ValueError):
                with database(link):
                    pass

    def test_concurrent_snapshots(self):
        from concurrent.futures import ThreadPoolExecutor
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"history.db"
            def write(i):
                return save_scan(p,"1","r","EC2",[{"arn":str(i)}])
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(write,range(8)))
            self.assertEqual(sum(not x["baseline_exists"] for x in results),1)
            self.assertEqual(len(history(p,"1","r","EC2")),8)

    def test_lambda_memory_options(self):
        class Lambda:
            def get(self, **kwargs):
                return {"lambdaFunctionRecommendations":[{"functionArn":"arn:aws:lambda:ap-northeast-1:123:function:f","memorySizeRecommendationOptions":[{"rank":1,"memorySize":256,"savingsOpportunity":{"estimatedMonthlySavings":{"currency":"USD","value":3}}}]}]}
        from finops_history import savings_summary
        rows = recommendations(Lambda(),"get","lambdaFunctionRecommendations","123","ap-northeast-1")
        self.assertEqual(rows[0]["target"],256)
        self.assertEqual(savings_summary(rows)["estimated_usd"],3)

    def test_ecs_cpu_memory_pair(self):
        class ECS:
            def get(self, **kwargs):
                return {"items":[{"serviceArn":"ecs","serviceRecommendationOptions":[{"cpu":512,"memory":1024}]}]}
        self.assertEqual(recommendations(ECS(),"get","items")[0]["target"],{"cpu":512,"memory":1024})

    def test_rds_storage_and_instance_overlap(self):
        from finops_history import savings_summary
        class RDS:
            def get(self, **kwargs):
                savings = {"estimatedMonthlySavings":{"currency":"USD","value":10}}
                return {"rdsDBRecommendations":[{"resourceArn":"rds","instanceFinding":"Underprovisioned","storageFinding":"NotOptimized","instanceRecommendationOptions":[{"rank":1,"dbInstanceClass":"db.t4g.small","savingsOpportunity":savings}],"storageRecommendationOptions":[{"rank":1,"storageConfiguration":{"storageType":"gp3","allocatedStorage":20},"savingsOpportunity":savings}]}]}
        rows = recommendations(RDS(),"get","rdsDBRecommendations")
        self.assertEqual([r["component"] for r in rows],["instance","storage"])
        self.assertEqual(rows[1]["target"]["storageType"],"gp3")
        self.assertIsNone(savings_summary(rows)["estimated_usd"])
