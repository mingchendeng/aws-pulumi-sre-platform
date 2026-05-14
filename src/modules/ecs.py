import pulumi
import pulumi_aws as aws
from src.types import ComputeConfig, EcsOutputs, SecurityOutputs, TagsConfig, VpcOutputs
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


class EcsModule(pulumi.ComponentResource):
    def __init__(self, name: str, compute_cfg: ComputeConfig,
                 tags_cfg: TagsConfig, vpc_outputs: VpcOutputs,
                 security_outputs: SecurityOutputs,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:EcsModule", name, None, opts)
        tags = create_tags(tags_cfg)

        execution_role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "ecs-execution"),
            assume_role_policy="""{
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "ecs-tasks.amazonaws.com"},
                    "Action": "sts:AssumeRole"
                }]
            }""",
            managed_policy_arns=[
                "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy",
            ],
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "ecs-execution")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        task_role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "ecs-task"),
            assume_role_policy="""{
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "ecs-tasks.amazonaws.com"},
                    "Action": "sts:AssumeRole"
                }]
            }""",
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "ecs-task")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        cluster = aws.ecs.Cluster(
            create_resource_name(tags_cfg, "ecs", "main"),
            settings=[aws.ecs.ClusterSettingArgs(
                name="containerInsights", value="enabled",
            )],
            tags={**tags, "Name": create_resource_name(tags_cfg, "ecs", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        lb_sg = aws.ec2.SecurityGroup(
            create_resource_name(tags_cfg, "sg", "alb"),
            vpc_id=vpc_outputs.vpc_id,
            description="ALB security group",
            ingress=[
                aws.ec2.SecurityGroupIngressArgs(
                    protocol="tcp", from_port=80, to_port=80, cidr_blocks=["0.0.0.0/0"],
                ),
                aws.ec2.SecurityGroupIngressArgs(
                    protocol="tcp", from_port=443, to_port=443, cidr_blocks=["0.0.0.0/0"],
                ),
            ],
            egress=[aws.ec2.SecurityGroupEgressArgs(
                protocol="-1", from_port=0, to_port=0, cidr_blocks=["0.0.0.0/0"],
            )],
            tags={**tags, "Name": create_resource_name(tags_cfg, "sg", "alb")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        alb = aws.lb.LoadBalancer(
            create_resource_name(tags_cfg, "alb", "main"),
            internal=False,
            load_balancer_type="application",
            security_groups=[lb_sg.id],
            subnets=vpc_outputs.public_subnet_ids,
            enable_deletion_protection=False,
            tags={**tags, "Name": create_resource_name(tags_cfg, "alb", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        tg = aws.lb.TargetGroup(
            create_resource_name(tags_cfg, "tg", "ecs"),
            port=80,
            protocol="HTTP",
            target_type="ip",
            vpc_id=vpc_outputs.vpc_id,
            health_check=aws.lb.TargetGroupHealthCheckArgs(
                path="/health", interval=30, timeout=5,
                healthy_threshold=2, unhealthy_threshold=3,
            ),
            tags={**tags, "Name": create_resource_name(tags_cfg, "tg", "ecs")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.lb.Listener(
            create_resource_name(tags_cfg, "listener", "http"),
            load_balancer_arn=alb.arn,
            port=80,
            protocol="HTTP",
            default_actions=[aws.lb.ListenerDefaultActionArgs(
                type="forward", target_group_arn=tg.arn,
            )],
            opts=pulumi.ResourceOptions(parent=self),
        )

        log_group = aws.cloudwatch.LogGroup(
            create_resource_name(tags_cfg, "log-group", "ecs"),
            retention_in_days=30,
            tags={**tags, "Name": create_resource_name(tags_cfg, "log-group", "ecs")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        task_def = aws.ecs.TaskDefinition(
            create_resource_name(tags_cfg, "td", "app"),
            family=create_resource_name(tags_cfg, "td", "app"),
            network_mode="awsvpc",
            requires_compatibilities=["FARGATE"],
            cpu="256",
            memory="512",
            execution_role_arn=execution_role.arn,
            task_role_arn=task_role.arn,
            container_definitions=pulumi.Output.all(log_group=log_group.name).apply(
                lambda vals: pulumi.Output.from_input(
                    _build_container_defs(vals["log_group"], tags_cfg)
                )
            ),
            tags={**tags, "Name": create_resource_name(tags_cfg, "td", "app")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.ecs.Service(
            create_resource_name(tags_cfg, "service", "app"),
            cluster=cluster.arn,
            task_definition=task_def.arn,
            desired_count=compute_cfg.ecs_desired_capacity,
            launch_type="FARGATE",
            network_configuration=aws.ecs.ServiceNetworkConfigurationArgs(
                assign_public_ip=False,
                subnets=vpc_outputs.private_subnet_ids,
                security_groups=[vpc_outputs.private_security_group_id],
            ),
            load_balancers=[aws.ecs.ServiceLoadBalancerArgs(
                target_group_arn=tg.arn,
                container_name="app",
                container_port=80,
            )],
            deployment_circuit_breaker=aws.ecs.ServiceDeploymentCircuitBreakerArgs(
                enable=True, rollback=True,
            ),
            tags={**tags, "Name": create_resource_name(tags_cfg, "service", "app")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.outputs = EcsOutputs(
            cluster_id=cluster.id,
            cluster_arn=cluster.arn,
            cluster_name=cluster.name,
            task_role_arn=task_role.arn,
            execution_role_arn=execution_role.arn,
        )
        self.register_outputs({"outputs": self.outputs})


def _build_container_defs(log_group_name: str, tags_cfg: TagsConfig) -> str:
    import json
    return json.dumps([{
        "name": "app",
        "image": "nginx:latest",
        "essential": True,
        "portMappings": [{
            "containerPort": 80, "protocol": "tcp",
        }],
        "logConfiguration": {
            "logDriver": "awslogs",
            "options": {
                "awslogs-group": log_group_name,
                "awslogs-region": "ap-northeast-1",
                "awslogs-stream-prefix": "ecs",
            },
        },
        "environment": [
            {"name": "ENV", "value": tags_cfg.environment},
        ],
    }])
