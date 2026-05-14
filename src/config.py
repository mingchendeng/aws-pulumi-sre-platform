import pulumi
from src.types import (
    ComputeConfig,
    DatabaseConfig,
    DnsConfig,
    EnvironmentConfig,
    LambdaConfig,
    MonitoringConfig,
    NetworkConfig,
    StorageConfig,
)

config = pulumi.Config("iac")


def get_env_config() -> EnvironmentConfig:
    return EnvironmentConfig(
        environment=config.require("environment"),
        owner=config.require("owner"),
        project=config.require("project"),
    )


def get_network_config() -> NetworkConfig:
    return NetworkConfig(
        vpc_cidr=config.require("vpcCidr"),
        availability_zones=config.require_object("availabilityZones"),
        enable_nat_gateway=config.require_bool("enableNatGateway"),
        enable_vpc_flow_logs=config.require_bool("enableVpcFlowLogs"),
        enable_vpc_endpoints=config.require_bool("enableVpcEndpoints"),
    )


def get_database_config() -> DatabaseConfig:
    return DatabaseConfig(
        rds_instance_class=config.require("rdsInstanceClass"),
        rds_engine=config.require("rdsEngine"),
        rds_engine_version=config.require("rdsEngineVersion"),
        rds_allocated_storage=config.require_int("rdsAllocatedStorage"),
        rds_multi_az=config.require_bool("rdsMultiAz"),
        rds_backup_retention_days=config.require_int("rdsBackupRetentionDays"),
        rds_deletion_protection=config.require_bool("rdsDeletionProtection"),
        elasticache_node_type=config.require("elasticacheNodeType"),
        elasticache_num_nodes=config.require_int("elasticacheNumNodes"),
    )


def get_compute_config() -> ComputeConfig:
    return ComputeConfig(
        ecs_instance_type=config.require("ecsInstanceType"),
        ecs_min_capacity=config.require_int("ecsMinCapacity"),
        ecs_max_capacity=config.require_int("ecsMaxCapacity"),
        ecs_desired_capacity=config.require_int("ecsDesiredCapacity"),
        eks_instance_type=config.require("eksInstanceType"),
        eks_min_size=config.require_int("eksMinSize"),
        eks_max_size=config.require_int("eksMaxSize"),
        eks_desired_size=config.require_int("eksDesiredSize"),
    )


def get_lambda_config() -> LambdaConfig:
    return LambdaConfig(
        lambda_memory_size=config.require_int("lambdaMemorySize"),
        lambda_reserved_concurrency=config.require_int("lambdaReservedConcurrency"),
        lambda_timeout=config.require_int("lambdaTimeout"),
    )


def get_storage_config() -> StorageConfig:
    return StorageConfig(
        s3_bucket_name_prefix=config.require("s3BucketNamePrefix"),
        enable_cloud_front=config.require_bool("enableCloudFront"),
    )


def get_monitoring_config() -> MonitoringConfig:
    return MonitoringConfig(
        alarm_email=config.require("alarmEmail"),
        log_retention_days=config.require_int("logRetentionDays"),
    )


def get_dns_config() -> DnsConfig:
    return DnsConfig(
        domain_name=config.require("domainName"),
        hosted_zone_id=config.get("hostedZoneId", ""),
    )


env = get_env_config()
network = get_network_config()
database = get_database_config()
compute = get_compute_config()
lambda_cfg = get_lambda_config()
storage = get_storage_config()
monitoring = get_monitoring_config()
dns = get_dns_config()
