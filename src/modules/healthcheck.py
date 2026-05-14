import json
import pulumi
import pulumi_aws as aws
from src.types import DnsConfig, HealthcheckOutputs, TagsConfig, VpcOutputs
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


class HealthcheckModule(pulumi.ComponentResource):
    def __init__(self, name: str, dns_cfg: DnsConfig,
                 tags_cfg: TagsConfig, vpc_outputs: VpcOutputs = None,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:HealthcheckModule", name, None, opts)
        tags = create_tags(tags_cfg)

        health_checks = []
        for i, endpoint in enumerate(["https://app.example.com/health"]):
            hc = aws.route53.HealthCheck(
                create_resource_name(tags_cfg, "route53-hc", f"app-{i}"),
                fqdn=endpoint,
                port=443,
                type="HTTPS",
                resource_path="/health",
                failure_threshold=3,
                request_interval=30,
                tags={**tags, "Name": create_resource_name(tags_cfg, "route53-hc", f"app-{i}")},
                opts=pulumi.ResourceOptions(parent=self),
            )
            health_checks.append(hc)

        canary_role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "canary"),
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
                "arn:aws:iam::aws:policy/CloudWatchSyntheticsFullAccess",
            ],
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "canary")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        canary = aws.synthetics.Canary(
            create_resource_name(tags_cfg, "canary", "web"),
            name=create_resource_name(tags_cfg, "canary", "web"),
            artifact_s3_location=f"s3://{_create_canary_bucket(tags_cfg, tags, self)}/canary",
            execution_role_arn=canary_role.arn,
            handler="index.handler",
            runtime_version="syn-python-selenium-3.0",
            schedule=aws.synthetics.CanaryScheduleArgs(
                expression="rate(5 minutes)",
                duration_in_seconds=0,
            ),
            start_canary=True,
            success_retention_period_in_days=7,
            failure_retention_period_in_days=14,
            run_config=aws.synthetics.CanaryRunConfigArgs(
                timeout_in_seconds=60,
                memory_in_mb=1024,
            ),
            tags={**tags, "Name": create_resource_name(tags_cfg, "canary", "web")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.outputs = HealthcheckOutputs(
            health_check_ids=[hc.id for hc in health_checks],
            canary_name=canary.name,
        )
        self.register_outputs({"outputs": self.outputs})


def _create_canary_bucket(
    tags_cfg: TagsConfig, tags: dict, parent: pulumi.ComponentResource
) -> pulumi.Output[str]:
    bucket = aws.s3.BucketV2(
        create_resource_name(tags_cfg, "s3", "canary-results"),
        force_destroy=True,
        tags={**tags, "Name": create_resource_name(tags_cfg, "s3", "canary-results")},
        opts=pulumi.ResourceOptions(parent=parent),
    )
    return bucket.id
