"""配置加载测试（无 Pulumi 上下文时跳过集成测试）"""
from src.types import (
    EnvironmentConfig, NetworkConfig, DatabaseConfig, ComputeConfig,
    LambdaConfig, TagsConfig,
)


def test_env_config_defaults():
    cfg = EnvironmentConfig(environment="dev", owner="me", project="test")
    assert cfg.environment == "dev"
    assert cfg.owner == "me"
    assert cfg.project == "test"


def test_network_config():
    cfg = NetworkConfig(
        vpc_cidr="10.0.0.0/16",
        availability_zones=["ap-northeast-1a", "ap-northeast-1c"],
        enable_nat_gateway=True,
        enable_vpc_flow_logs=True,
        enable_vpc_endpoints=False,
    )
    assert cfg.vpc_cidr == "10.0.0.0/16"
    assert len(cfg.availability_zones) == 2


def test_database_config():
    cfg = DatabaseConfig(
        rds_instance_class="db.t4g.small",
        rds_engine="aurora-postgresql",
        rds_engine_version="16.4",
        rds_allocated_storage=100,
        rds_multi_az=False,
        rds_backup_retention_days=7,
        rds_deletion_protection=False,
        elasticache_node_type="cache.t4g.micro",
        elasticache_num_nodes=1,
    )
    assert cfg.rds_engine == "aurora-postgresql"


def test_compute_config():
    cfg = ComputeConfig(
        ecs_instance_type="t4g.small",
        ecs_min_capacity=1,
        ecs_max_capacity=4,
        ecs_desired_capacity=1,
        eks_instance_type="t3.medium",
        eks_min_size=1,
        eks_max_size=3,
        eks_desired_size=1,
    )
    assert cfg.ecs_min_capacity == 1
    assert cfg.eks_max_size == 3


def test_lambda_config():
    cfg = LambdaConfig(
        lambda_memory_size=128,
        lambda_reserved_concurrency=10,
        lambda_timeout=30,
    )
    assert cfg.lambda_timeout == 30


def test_tags_config_defaults():
    cfg = TagsConfig(environment="dev", project="myapp", owner="me")
    assert cfg.managed_by == "pulumi"
