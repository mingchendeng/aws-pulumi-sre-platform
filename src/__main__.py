"""
Pulumi 程序入口 — 编排所有基础设施模块
"""
import pulumi
from src.config import (
    env, network, database, compute, lambda_cfg,
    storage, monitoring, dns,
)
from src.types import TagsConfig
from src.modules.iam import IamModule
from src.modules.vpc import VpcModule
from src.modules.s3 import S3Module
from src.modules.rds import RdsModule
from src.modules.ecs import EcsModule
from src.modules.eks import EksModule
from src.modules.lambda_ import LambdaModule
from src.modules.monitoring import MonitoringModule
from src.modules.cicd import CicdModule
from src.modules.healthcheck import HealthcheckModule
from src.modules.slo import SloModule

tags_cfg = TagsConfig(
    environment=env.environment,
    project=env.project,
    owner=env.owner,
)

# ── 1. IAM (安全基础: KMS / WAF / FlowLog) ──
iam = IamModule("iam", tags_cfg)

# ── 2. VPC (网络基础) ──
vpc = VpcModule("vpc", network, tags_cfg, iam.outputs)

# ── 3. S3 (对象存储) ──
s3 = S3Module("s3", storage, tags_cfg, iam.outputs)

# ── 4. RDS (Aurora + ElastiCache) ──
rds = RdsModule("rds", database, tags_cfg, vpc.outputs, iam.outputs)

# ── 5. ECS (Fargate 容器) ──
ecs = EcsModule("ecs", compute, tags_cfg, vpc.outputs, iam.outputs)

# ── 6. EKS (Kubernetes) ──
eks = EksModule("eks", compute, tags_cfg, vpc.outputs, iam.outputs)

# ── 7. Lambda ──
fn = LambdaModule("lambda", lambda_cfg, tags_cfg, iam.outputs)

# ── 8. 监控 (CloudWatch / SNS) ──
mon = MonitoringModule("monitoring", monitoring, tags_cfg, vpc.outputs)

# ── 9. CI/CD ──
cicd = CicdModule("cicd", tags_cfg, iam.outputs)

# ── 10. 健康检查 ──
health = HealthcheckModule("healthcheck", dns, tags_cfg, vpc.outputs)

# ── 11. SLO ──
slo = SloModule("slo", monitoring, tags_cfg)

# ── Stack Outputs ──
pulumi.export("vpc_id", vpc.outputs.vpc_id)
pulumi.export("vpc_cidr", vpc.outputs.vpc_cidr)
pulumi.export("public_subnet_ids", vpc.outputs.public_subnet_ids)
pulumi.export("private_subnet_ids", vpc.outputs.private_subnet_ids)
pulumi.export("intra_subnet_ids", vpc.outputs.intra_subnet_ids)
pulumi.export("kms_key_arn", iam.outputs.kms_key_arn)
pulumi.export("waf_web_acl_arn", iam.outputs.waf_web_acl_arn)
pulumi.export("s3_bucket_name", s3.bucket_name)
pulumi.export("s3_bucket_arn", s3.bucket_arn)
pulumi.export("rds_cluster_endpoint", rds.outputs.cluster_endpoint)
pulumi.export("rds_secret_arn", rds.outputs.secret_arn)
pulumi.export("ecs_cluster_name", ecs.outputs.cluster_name)
pulumi.export("ecs_cluster_arn", ecs.outputs.cluster_arn)
pulumi.export("eks_cluster_name", eks.outputs.cluster_name)
pulumi.export("eks_cluster_endpoint", eks.outputs.cluster_endpoint)
pulumi.export("lambda_function_name", fn.outputs.function_name)
pulumi.export("sns_topic_arn", mon.outputs.sns_topic_arn)
pulumi.export("cicd_repo_name", cicd.outputs.repo_name)
pulumi.export("cicd_pipeline_name", cicd.outputs.pipeline_name)
pulumi.export("canary_name", health.outputs.canary_name)
pulumi.export("slo_dashboard_name", slo.outputs.dashboard_name)
