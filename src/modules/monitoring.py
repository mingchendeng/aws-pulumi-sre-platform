import json
import pulumi
import pulumi_aws as aws
from src.types import MonitoringConfig, MonitoringOutputs, TagsConfig, VpcOutputs
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


class MonitoringModule(pulumi.ComponentResource):
    def __init__(self, name: str, mon_cfg: MonitoringConfig,
                 tags_cfg: TagsConfig, vpc_outputs: VpcOutputs = None,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:MonitoringModule", name, None, opts)
        tags = create_tags(tags_cfg)

        topic = aws.sns.Topic(
            create_resource_name(tags_cfg, "sns", "alarms"),
            display_name=f"{tags_cfg.project}-{tags_cfg.environment}-alarms",
            tags={**tags, "Name": create_resource_name(tags_cfg, "sns", "alarms")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.sns.TopicSubscription(
            create_resource_name(tags_cfg, "sns-sub", "alarms"),
            topic=topic.arn,
            protocol="email",
            endpoint=mon_cfg.alarm_email,
            opts=pulumi.ResourceOptions(parent=self),
        )

        alarm_arns = {}
        alarm_defs = {
            "cpu-utilization": {
                "metric_name": "CPUUtilization",
                "namespace": "AWS/EC2",
                "threshold": "80",
                "period": 300,
                "eval_periods": 2,
                "statistic": "Average",
                "comparison_operator": "GreaterThanThreshold",
            },
            "unauthorized-api-calls": {
                "metric_name": "UnauthorizedApiCalls",
                "namespace": "CloudTrailMetrics",
                "threshold": "1",
                "period": 300,
                "eval_periods": 1,
                "statistic": "Sum",
                "comparison_operator": "GreaterThanThreshold",
            },
        }

        for alarm_name, defn in alarm_defs.items():
            alarm = aws.cloudwatch.MetricAlarm(
                create_resource_name(tags_cfg, "alarm", alarm_name),
                alarm_description=f"Alarm: {alarm_name} for {tags_cfg.environment}",
                metric_name=defn["metric_name"],
                namespace=defn["namespace"],
                threshold=float(defn["threshold"]),
                period=defn["period"],
                evaluation_periods=defn["eval_periods"],
                statistic=defn["statistic"],
                comparison_operator=defn["comparison_operator"],
                alarm_actions=[topic.arn],
                ok_actions=[topic.arn],
                tags={**tags, "Name": create_resource_name(tags_cfg, "alarm", alarm_name)},
                opts=pulumi.ResourceOptions(parent=self),
            )
            alarm_arns[alarm_name] = alarm.arn

        dashboard_body = pulumi.Output.all(
            vpc_id=vpc_outputs.vpc_id if vpc_outputs else pulumi.Output.from_input(""),
        ).apply(lambda vals: _build_dashboard_json(tags_cfg, vals.get("vpc_id", "")))

        aws.cloudwatch.Dashboard(
            create_resource_name(tags_cfg, "dashboard", "main"),
            dashboard_name=f"{tags_cfg.project}-{tags_cfg.environment}-dashboard",
            dashboard_body=dashboard_body,
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.cloudwatch.LogGroup(
            create_resource_name(tags_cfg, "log-group", "monitoring"),
            retention_in_days=mon_cfg.log_retention_days,
            tags={**tags, "Name": create_resource_name(tags_cfg, "log-group", "monitoring")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.outputs = MonitoringOutputs(
            sns_topic_arn=topic.arn,
            alarm_arns=alarm_arns,
        )
        self.register_outputs({"outputs": self.outputs})


def _build_dashboard_json(tags_cfg: TagsConfig, vpc_id: str) -> str:
    return json.dumps({
        "widgets": [
            {
                "type": "metric",
                "properties": {
                    "metrics": [
                        ["AWS/EC2", "CPUUtilization", {"stat": "Average"}],
                    ],
                    "period": 300,
                    "stat": "Average",
                    "region": "ap-northeast-1",
                    "title": f"EC2 CPU - {tags_cfg.environment}",
                },
            },
            {
                "type": "metric",
                "properties": {
                    "metrics": [
                        ["AWS/VPN", "TunnelState", {"stat": "Average"}],
                    ],
                    "period": 300,
                    "stat": "Average",
                    "region": "ap-northeast-1",
                    "title": "VPN Tunnel State",
                },
            },
        ],
    })
