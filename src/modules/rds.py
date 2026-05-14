import json
import pulumi
import pulumi_aws as aws
import pulumi_random as random
from src.types import DatabaseConfig, RdsOutputs, SecurityOutputs, TagsConfig, VpcOutputs
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags



class RdsModule(pulumi.ComponentResource):
    def __init__(self, name: str, db_cfg: DatabaseConfig,
                 tags_cfg: TagsConfig, vpc_outputs: VpcOutputs,
                 security_outputs: SecurityOutputs,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:RdsModule", name, None, opts)
        tags = create_tags(tags_cfg)

        db_sg = aws.ec2.SecurityGroup(
            create_resource_name(tags_cfg, "sg", "rds"),
            vpc_id=vpc_outputs.vpc_id,
            description="Security group for Aurora cluster",
            ingress=[aws.ec2.SecurityGroupIngressArgs(
                protocol="tcp", from_port=5432, to_port=5432,
                security_groups=[vpc_outputs.private_security_group_id],
            )],
            egress=[aws.ec2.SecurityGroupEgressArgs(
                protocol="-1", from_port=0, to_port=0, cidr_blocks=["0.0.0.0/0"],
            )],
            tags={**tags, "Name": create_resource_name(tags_cfg, "sg", "rds")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        subnet_group = aws.rds.SubnetGroup(
            create_resource_name(tags_cfg, "dbsng", "aurora"),
            subnet_ids=vpc_outputs.private_subnet_ids,
            tags={**tags, "Name": create_resource_name(tags_cfg, "dbsng", "aurora")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        master_pass = random.RandomPassword(
            create_resource_name(tags_cfg, "rds-pass", "master"),
            length=32,
            special=False,
            opts=pulumi.ResourceOptions(parent=self),
        )

        cluster = aws.rds.Cluster(
            create_resource_name(tags_cfg, "rds", "aurora"),
            engine=db_cfg.rds_engine,
            engine_version=db_cfg.rds_engine_version,
            database_name="appdb",
            master_username="appadmin",
            master_password=master_pass.result,
            db_subnet_group_name=subnet_group.name,
            vpc_security_group_ids=[db_sg.id],
            port=5432,
            backup_retention_period=db_cfg.rds_backup_retention_days,
            preferred_backup_window="03:00-04:00",
            copy_tags_to_snapshot=True,
            deletion_protection=db_cfg.rds_deletion_protection,
            storage_encrypted=True,
            kms_key_id=security_outputs.kms_key_arn,
            skip_final_snapshot=True,
            tags={**tags, "Name": create_resource_name(tags_cfg, "rds", "aurora")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.rds.ClusterInstance(
            create_resource_name(tags_cfg, "rds-instance", "aurora-0"),
            cluster_identifier=cluster.id,
            instance_class=db_cfg.rds_instance_class,
            engine=db_cfg.rds_engine,
            engine_version=db_cfg.rds_engine_version,
            db_subnet_group_name=subnet_group.name,
            publicly_accessible=False,
            tags={**tags, "Name": create_resource_name(tags_cfg, "rds-instance", "aurora-0")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        secret = aws.secretsmanager.Secret(
            create_resource_name(tags_cfg, "secret", "rds"),
            description="Aurora master credentials",
            kms_key_id=security_outputs.kms_key_arn,
            tags={**tags, "Name": create_resource_name(tags_cfg, "secret", "rds")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        pulumi.Output.all(
            username="appadmin",
            password=master_pass.result,
            host=cluster.endpoint,
            port="5432",
            dbname="appdb",
        ).apply(lambda creds: aws.secretsmanager.SecretVersion(
            create_resource_name(tags_cfg, "secret-ver", "rds"),
            secret_id=secret.id,
            secret_string=json.dumps(creds),
            opts=pulumi.ResourceOptions(parent=self),
        ))

        elasticache_sg = aws.ec2.SecurityGroup(
            create_resource_name(tags_cfg, "sg", "redis"),
            vpc_id=vpc_outputs.vpc_id,
            description="Security group for ElastiCache Redis",
            ingress=[aws.ec2.SecurityGroupIngressArgs(
                protocol="tcp", from_port=6379, to_port=6379,
                security_groups=[vpc_outputs.private_security_group_id],
            )],
            egress=[aws.ec2.SecurityGroupEgressArgs(
                protocol="-1", from_port=0, to_port=0, cidr_blocks=["0.0.0.0/0"],
            )],
            tags={**tags, "Name": create_resource_name(tags_cfg, "sg", "redis")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        subnet_group_redis = aws.elasticache.SubnetGroup(
            create_resource_name(tags_cfg, "elasticache-sng", "redis"),
            subnet_ids=vpc_outputs.private_subnet_ids,
            tags={**tags, "Name": create_resource_name(tags_cfg, "elasticache-sng", "redis")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.elasticache.Cluster(
            create_resource_name(tags_cfg, "redis", "main"),
            engine="redis",
            node_type=db_cfg.elasticache_node_type,
            num_cache_nodes=db_cfg.elasticache_num_nodes,
            parameter_group_name="default.redis7",
            port=6379,
            subnet_group_name=subnet_group_redis.name,
            security_group_ids=[elasticache_sg.id],
            tags={**tags, "Name": create_resource_name(tags_cfg, "redis", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.outputs = RdsOutputs(
            cluster_endpoint=cluster.endpoint,
            cluster_reader_endpoint=cluster.reader_endpoint,
            cluster_arn=cluster.arn,
            cluster_id=cluster.id,
            security_group_id=db_sg.id,
            secret_arn=secret.arn,
        )
        self.register_outputs({"outputs": self.outputs})
