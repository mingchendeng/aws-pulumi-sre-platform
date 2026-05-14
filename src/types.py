from dataclasses import dataclass
from typing import List
import pulumi


@dataclass
class EnvironmentConfig:
    environment: str
    owner: str
    project: str


@dataclass
class NetworkConfig:
    vpc_cidr: str
    availability_zones: List[str]
    enable_nat_gateway: bool
    enable_vpc_flow_logs: bool
    enable_vpc_endpoints: bool


@dataclass
class DatabaseConfig:
    rds_instance_class: str
    rds_engine: str
    rds_engine_version: str
    rds_allocated_storage: int
    rds_multi_az: bool
    rds_backup_retention_days: int
    rds_deletion_protection: bool
    elasticache_node_type: str
    elasticache_num_nodes: int


@dataclass
class ComputeConfig:
    ecs_instance_type: str
    ecs_min_capacity: int
    ecs_max_capacity: int
    ecs_desired_capacity: int
    eks_instance_type: str
    eks_min_size: int
    eks_max_size: int
    eks_desired_size: int


@dataclass
class LambdaConfig:
    lambda_memory_size: int
    lambda_reserved_concurrency: int
    lambda_timeout: int


@dataclass
class StorageConfig:
    s3_bucket_name_prefix: str
    enable_cloud_front: bool


@dataclass
class MonitoringConfig:
    alarm_email: str
    log_retention_days: int


@dataclass
class DnsConfig:
    domain_name: str
    hosted_zone_id: str


@dataclass
class TagsConfig:
    environment: str
    project: str
    owner: str
    managed_by: str = "pulumi"


@dataclass
class VpcOutputs:
    vpc_id: pulumi.Output[str]
    vpc_cidr: str
    public_subnet_ids: List[pulumi.Output[str]]
    private_subnet_ids: List[pulumi.Output[str]]
    intra_subnet_ids: List[pulumi.Output[str]]
    public_security_group_id: pulumi.Output[str]
    private_security_group_id: pulumi.Output[str]
    database_subnet_group_name: pulumi.Output[str]
    vpc_endpoints: dict


@dataclass
class RdsOutputs:
    cluster_endpoint: pulumi.Output[str]
    cluster_reader_endpoint: pulumi.Output[str]
    cluster_arn: pulumi.Output[str]
    cluster_id: pulumi.Output[str]
    security_group_id: pulumi.Output[str]
    secret_arn: pulumi.Output[str]


@dataclass
class EcsOutputs:
    cluster_id: pulumi.Output[str]
    cluster_arn: pulumi.Output[str]
    cluster_name: pulumi.Output[str]
    task_role_arn: pulumi.Output[str]
    execution_role_arn: pulumi.Output[str]


@dataclass
class SecurityOutputs:
    kms_key_arn: pulumi.Output[str]
    flow_log_role_arn: pulumi.Output[str]
    vpc_flow_log_group: pulumi.Output[str]
    waf_web_acl_arn: pulumi.Output[str]
    waf_web_acl_id: pulumi.Output[str]


@dataclass
class EksOutputs:
    cluster_name: pulumi.Output[str]
    cluster_arn: pulumi.Output[str]
    cluster_endpoint: pulumi.Output[str]
    kubeconfig: pulumi.Output[str]
    node_role_arn: pulumi.Output[str]
    oidc_provider_arn: pulumi.Output[str]


@dataclass
class LambdaOutputs:
    function_name: pulumi.Output[str]
    function_arn: pulumi.Output[str]
    role_arn: pulumi.Output[str]
    log_group_name: pulumi.Output[str]


@dataclass
class MonitoringOutputs:
    sns_topic_arn: pulumi.Output[str]
    alarm_arns: dict


@dataclass
class CicdOutputs:
    repo_name: pulumi.Output[str]
    build_project_names: list
    pipeline_name: pulumi.Output[str]


@dataclass
class HealthcheckOutputs:
    health_check_ids: list
    canary_name: pulumi.Output[str]


@dataclass
class SloOutputs:
    dashboard_name: pulumi.Output[str]
    metric_names: list
