import json
import pulumi
import pulumi_aws as aws
from src.types import SecurityOutputs, TagsConfig
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


class IamModule(pulumi.ComponentResource):
    def __init__(self, name: str, tags_cfg: TagsConfig,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:IamModule", name, None, opts)
        tags = create_tags(tags_cfg)

        flow_log_role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "vpc-flow-log"),
            assume_role_policy=json.dumps({
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "vpc-flow-logs.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }],
            }),
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "vpc-flow-log")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.iam.RolePolicyAttachment(
            create_resource_name(tags_cfg, "role-attach", "vpc-flow-log"),
            role=flow_log_role.name,
            policy_arn="arn:aws:iam::aws:policy/service-role/AmazonAPIGatewayPushToCloudWatchLogs",
            opts=pulumi.ResourceOptions(parent=self),
        )

        flow_log_group = aws.cloudwatch.LogGroup(
            create_resource_name(tags_cfg, "log-group", "vpc-flow-log"),
            retention_in_days=90,
            tags={**tags, "Name": create_resource_name(tags_cfg, "log-group", "vpc-flow-log")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        account_id = aws.get_caller_identity().account_id
        kms_key = aws.kms.Key(
            create_resource_name(tags_cfg, "kms", "main"),
            description=f"KMS key for {tags_cfg.environment} - managed by Pulumi",
            deletion_window_in_days=30,
            enable_key_rotation=True,
            policy=json.dumps({
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"AWS": "*"},
                    "Action": [
                        "kms:Decrypt", "kms:Encrypt",
                        "kms:GenerateDataKey*", "kms:ReEncrypt*",
                        "kms:DescribeKey",
                    ],
                    "Resource": "*",
                    "Condition": {
                        "StringEquals": {"kms:CallerAccount": account_id},
                    },
                }],
            }),
            tags={**tags, "Name": create_resource_name(tags_cfg, "kms", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        waf = aws.wafv2.WebAcl(
            create_resource_name(tags_cfg, "waf", "main"),
            scope="REGIONAL",
            description=f"WAF WebACL for {tags_cfg.environment}",
            default_action=aws.wafv2.WebAclDefaultActionArgs(allow={}),
            rules=[
                aws.wafv2.WebAclRuleArgs(
                    name="AWS-AWSManagedRulesCommonRuleSet",
                    priority=1,
                    statement=aws.wafv2.WebAclRuleStatementArgs(
                        managed_rule_group_statement=aws.wafv2.WebAclRuleStatementManagedRuleGroupStatementArgs(
                            vendor_name="AWS", name="AWSManagedRulesCommonRuleSet",
                        ),
                    ),
                    override_action=aws.wafv2.WebAclRuleOverrideActionArgs(none={}),
                    visibility_config=aws.wafv2.WebAclRuleVisibilityConfigArgs(
                        sampled_requests_enabled=True,
                        cloudwatch_metrics_enabled=True,
                        metric_name="AWSCommonRulesMetric",
                    ),
                ),
                aws.wafv2.WebAclRuleArgs(
                    name="AWS-AWSManagedRulesSQLiRuleSet",
                    priority=2,
                    statement=aws.wafv2.WebAclRuleStatementArgs(
                        managed_rule_group_statement=aws.wafv2.WebAclRuleStatementManagedRuleGroupStatementArgs(
                            vendor_name="AWS", name="AWSManagedRulesSQLiRuleSet",
                        ),
                    ),
                    override_action=aws.wafv2.WebAclRuleOverrideActionArgs(none={}),
                    visibility_config=aws.wafv2.WebAclRuleVisibilityConfigArgs(
                        sampled_requests_enabled=True,
                        cloudwatch_metrics_enabled=True,
                        metric_name="AWSSQLiRulesMetric",
                    ),
                ),
                aws.wafv2.WebAclRuleArgs(
                    name="RateLimit",
                    priority=5,
                    statement=aws.wafv2.WebAclRuleStatementArgs(
                        rate_based_statement=aws.wafv2.WebAclRuleStatementRateBasedStatementArgs(
                            limit=2000, aggregate_key_type="IP",
                        ),
                    ),
                    action=aws.wafv2.WebAclRuleActionArgs(block={}),
                    visibility_config=aws.wafv2.WebAclRuleVisibilityConfigArgs(
                        sampled_requests_enabled=True,
                        cloudwatch_metrics_enabled=True,
                        metric_name="RateLimitMetric",
                    ),
                ),
            ],
            visibility_config=aws.wafv2.WebAclVisibilityConfigArgs(
                cloudwatch_metrics_enabled=True,
                metric_name="mainWAFMetric",
                sampled_requests_enabled=True,
            ),
            tags={**tags, "Name": create_resource_name(tags_cfg, "waf", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.outputs = SecurityOutputs(
            kms_key_arn=kms_key.arn,
            flow_log_role_arn=flow_log_role.arn,
            vpc_flow_log_group=flow_log_group.name,
            waf_web_acl_arn=waf.arn,
            waf_web_acl_id=waf.id,
        )
        self.register_outputs({"outputs": self.outputs})
