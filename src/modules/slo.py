import json
import pulumi
import pulumi_aws as aws
from src.types import MonitoringConfig, SloOutputs, TagsConfig
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


class SloModule(pulumi.ComponentResource):
    def __init__(self, name: str, mon_cfg: MonitoringConfig,
                 tags_cfg: TagsConfig,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:SloModule", name, None, opts)
        tags = create_tags(tags_cfg)

        sli_metrics = {
            "availability": {
                "namespace": "AWS/ApplicationELB",
                "metric_name": "RequestCount",
                "stat": "Sum",
                "period": 300,
                "target": 99.9,
            },
            "latency": {
                "namespace": "AWS/ApplicationELB",
                "metric_name": "TargetResponseTime",
                "stat": "Average",
                "period": 300,
                "target": 0.5,
            },
        }

        metric_names = []
        for sli_name, defn in sli_metrics.items():
            alarm = aws.cloudwatch.MetricAlarm(
                create_resource_name(tags_cfg, "slo-alarm", sli_name),
                alarm_description=f"SLO alarm: {sli_name} for {tags_cfg.environment}",
                metric_name=defn["metric_name"],
                namespace=defn["namespace"],
                threshold=float(defn["target"]),
                period=defn["period"],
                evaluation_periods=2,
                statistic=defn["stat"],
                comparison_operator="LessThanThreshold",
                tags={**tags, "Name": create_resource_name(tags_cfg, "slo-alarm", sli_name)},
                opts=pulumi.ResourceOptions(parent=self),
            )
            metric_names.append(alarm.id)

        slo_dashboard_body = pulumi.Output.from_input(
            json.dumps(_build_slo_dashboard(tags_cfg, sli_metrics))
        )

        dashboard = aws.cloudwatch.Dashboard(
            create_resource_name(tags_cfg, "dashboard", "slo"),
            dashboard_name=f"{tags_cfg.project}-{tags_cfg.environment}-slo",
            dashboard_body=slo_dashboard_body,
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.outputs = SloOutputs(
            dashboard_name=dashboard.dashboard_name,
            metric_names=metric_names,
        )
        self.register_outputs({"outputs": self.outputs})


def _build_slo_dashboard(tags_cfg: TagsConfig,
                          sli_metrics: dict) -> dict:
    widgets = []
    for sli_name, defn in sli_metrics.items():
        widgets.append({
            "type": "metric",
            "properties": {
                "metrics": [[
                    defn["namespace"],
                    defn["metric_name"],
                    {"stat": defn["stat"]},
                ]],
                "period": defn["period"],
                "stat": defn["stat"],
                "region": "ap-northeast-1",
                "title": f"SLO: {sli_name} - {tags_cfg.environment}",
                "annotations": {
                    "horizontal": [{
                        "label": f"Target: {defn['target']}",
                        "value": defn["target"],
                    }],
                },
            },
        })
    return {"widgets": widgets}
