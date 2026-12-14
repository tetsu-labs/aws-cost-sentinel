"""Offline API contract checks; no AWS requests or credential discovery."""
import unittest
from botocore.session import get_session

class OptimizerContractTests(unittest.TestCase):
    def test_operations(self):
        model = get_session().get_service_model("compute-optimizer")
        pairs = [
            ("GetEC2InstanceRecommendations","instanceRecommendations","instanceArn"),
            ("GetEBSVolumeRecommendations","volumeRecommendations","volumeArn"),
            ("GetLambdaFunctionRecommendations","lambdaFunctionRecommendations","functionArn"),
            ("GetRDSDatabaseRecommendations","rdsDBRecommendations","resourceArn"),
            ("GetECSServiceRecommendations","ecsServiceRecommendations","serviceArn"),
        ]
        for operation, result, arn in pairs:
            with self.subTest(operation=operation):
                op = model.operation_model(operation)
                self.assertIn("accountIds",op.input_shape.members)
                self.assertIn("nextToken",op.input_shape.members)
                self.assertIn(result,op.output_shape.members)
                self.assertIn(arn,op.output_shape.members[result].member.members)

    def test_option_shapes(self):
        model = get_session().get_service_model("compute-optimizer")
        lambda_members = model.operation_model("GetLambdaFunctionRecommendations").output_shape.members["lambdaFunctionRecommendations"].member.members
        self.assertIn("memorySizeRecommendationOptions",lambda_members)
        rds_members = model.operation_model("GetRDSDatabaseRecommendations").output_shape.members["rdsDBRecommendations"].member.members
        self.assertIn("instanceRecommendationOptions",rds_members)
        self.assertIn("storageRecommendationOptions",rds_members)
        ecs_members = model.operation_model("GetECSServiceRecommendations").output_shape.members["ecsServiceRecommendations"].member.members
        self.assertIn("serviceRecommendationOptions",ecs_members)
