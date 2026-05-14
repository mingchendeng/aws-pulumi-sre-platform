import json
import pulumi
import pulumi_aws as aws
from src.types import LambdaConfig, LambdaOutputs, SecurityOutputs, TagsConfig
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


class LambdaModule(pulumi.ComponentResource):
    def __init__(self, name: str, lambda_cfg: LambdaConfig,
                 tags_cfg: TagsConfig, security_outputs: SecurityOutputs,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:LambdaModule", name, None, opts)
        tags = create_tags(tags_cfg)

        role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "lambda"),
            assume_role_policy=json.dumps({
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "lambda.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }],
            }),
            managed_policy_arns=[
                "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole",
                "arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess",
            ],
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "lambda")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        log_group = aws.cloudwatch.LogGroup(
            create_resource_name(tags_cfg, "log-group", "lambda"),
            retention_in_days=14,
            tags={**tags, "Name": create_resource_name(tags_cfg, "log-group", "lambda")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        fn = aws.lambda_.Function(
            create_resource_name(tags_cfg, "lambda", "main"),
            role=role.arn,
            runtime="python3.12",
            handler="index.handler",
            timeout=lambda_cfg.lambda_timeout,
            memory_size=lambda_cfg.lambda_memory_size,
            reserved_concurrent_executions=lambda_cfg.lambda_reserved_concurrency,
            tracing_config=aws.lambda_.FunctionTracingConfigArgs(
                mode="Active",
            ),
            code=pulumi.AssetArchive({
                "index.py": pulumi.StringAsset(
                    "def handler(event, context):\\n"
                    '    return {"statusCode": 200, "body": "Hello from Pulumi"}\\n'
                ),
            }),
            environment=aws.lambda_.FunctionEnvironmentArgs(
                variables={
                    "ENV": tags_cfg.environment,
                    "LOG_GROUP": log_group.name,
                },
            ),
            tags={**tags, "Name": create_resource_name(tags_cfg, "lambda", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.outputs = LambdaOutputs(
            function_name=fn.name,
            function_arn=fn.arn,
            role_arn=role.arn,
            log_group_name=log_group.name,
        )
        self.register_outputs({"outputs": self.outputs})
