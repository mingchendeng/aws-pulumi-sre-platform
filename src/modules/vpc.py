import pulumi
import pulumi_aws as aws
from ipaddress import IPv4Address
from src.types import NetworkConfig, SecurityOutputs, TagsConfig, VpcOutputs
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


def _parse_ip(ip: str) -> int:
    return int(IPv4Address(ip))


def _ip_to_str(num: int) -> str:
    return str(IPv4Address(num))


def _apply_cidr_offset(
    base_cidr: str, az_index: int, type_index: int, az_count: int
) -> str:
    parts = base_cidr.split("/")
    base = parts[0]
    bits = int(parts[1])
    base_num = _parse_ip(base)
    new_bits = bits + 2
    subnet_size = 1 << (32 - new_bits)
    offset = (az_index * 3 + type_index) * subnet_size
    new_base = base_num + offset
    return f"{_ip_to_str(new_base)}/{new_bits}"


class VpcModule(pulumi.ComponentResource):
    def __init__(self, name: str, network_cfg: NetworkConfig,
                 tags_cfg: TagsConfig, security_outputs: SecurityOutputs,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:VpcModule", name, None, opts)
        tags = create_tags(tags_cfg)
        az_count = len(network_cfg.availability_zones)

        vpc = aws.ec2.Vpc(
            create_resource_name(tags_cfg, "vpc", "main"),
            cidr_block=network_cfg.vpc_cidr,
            enable_dns_support=True,
            enable_dns_hostnames=True,
            instance_tenancy="default",
            tags={**tags, "Name": create_resource_name(tags_cfg, "vpc", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        nat_eips = []
        if network_cfg.enable_nat_gateway:
            for i in range(az_count):
                eip = aws.ec2.Eip(
                    create_resource_name(tags_cfg, "eip", f"nat-{i}"),
                    domain="vpc",
                    tags={**tags, "Name": create_resource_name(tags_cfg, "eip", f"nat-{i}")},
                    opts=pulumi.ResourceOptions(parent=self),
                )
                nat_eips.append(eip)

        igw = aws.ec2.InternetGateway(
            create_resource_name(tags_cfg, "igw", "main"),
            vpc_id=vpc.id,
            tags={**tags, "Name": create_resource_name(tags_cfg, "igw", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        public_subnets: list[aws.ec2.Subnet] = []
        private_subnets: list[aws.ec2.Subnet] = []
        intra_subnets: list[aws.ec2.Subnet] = []
        nat_gateways: list[aws.ec2.NatGateway] = []
        private_route_tables: list[aws.ec2.RouteTable] = []

        for i in range(az_count):
            az = network_cfg.availability_zones[i]

            pub_subnet = aws.ec2.Subnet(
                create_resource_name(tags_cfg, "subnet", f"public-{i}"),
                vpc_id=vpc.id,
                cidr_block=_apply_cidr_offset(network_cfg.vpc_cidr, i, 0, az_count),
                availability_zone=az,
                map_public_ip_on_launch=True,
                tags={
                    **tags,
                    "Name": create_resource_name(tags_cfg, "subnet", f"public-{i}"),
                    "Type": "public",
                    "kubernetes.io/role/elb": "1",
                },
                opts=pulumi.ResourceOptions(parent=self),
            )
            public_subnets.append(pub_subnet)

            priv_subnet = aws.ec2.Subnet(
                create_resource_name(tags_cfg, "subnet", f"private-{i}"),
                vpc_id=vpc.id,
                cidr_block=_apply_cidr_offset(network_cfg.vpc_cidr, i, 1, az_count),
                availability_zone=az,
                tags={
                    **tags,
                    "Name": create_resource_name(tags_cfg, "subnet", f"private-{i}"),
                    "Type": "private",
                    "kubernetes.io/role/internal-elb": "1",
                },
                opts=pulumi.ResourceOptions(parent=self),
            )
            private_subnets.append(priv_subnet)

            intra_subnet = aws.ec2.Subnet(
                create_resource_name(tags_cfg, "subnet", f"intra-{i}"),
                vpc_id=vpc.id,
                cidr_block=_apply_cidr_offset(network_cfg.vpc_cidr, i, 2, az_count),
                availability_zone=az,
                tags={
                    **tags,
                    "Name": create_resource_name(tags_cfg, "subnet", f"intra-{i}"),
                    "Type": "intra",
                },
                opts=pulumi.ResourceOptions(parent=self),
            )
            intra_subnets.append(intra_subnet)

            if network_cfg.enable_nat_gateway:
                ngw = aws.ec2.NatGateway(
                    create_resource_name(tags_cfg, "natgw", str(i)),
                    allocation_id=nat_eips[i].id,
                    subnet_id=pub_subnet.id,
                    tags={**tags, "Name": create_resource_name(tags_cfg, "natgw", str(i))},
                    opts=pulumi.ResourceOptions(parent=self),
                )
                nat_gateways.append(ngw)

        pub_rt = aws.ec2.RouteTable(
            create_resource_name(tags_cfg, "rtb", "public"),
            vpc_id=vpc.id,
            routes=[aws.ec2.RouteTableRouteArgs(
                cidr_block="0.0.0.0/0", gateway_id=igw.id,
            )],
            tags={**tags, "Name": create_resource_name(tags_cfg, "rtb", "public")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        for i in range(az_count):
            aws.ec2.RouteTableAssociation(
                create_resource_name(tags_cfg, "rtbassoc", f"public-{i}"),
                subnet_id=public_subnets[i].id,
                route_table_id=pub_rt.id,
                opts=pulumi.ResourceOptions(parent=self),
            )

            if network_cfg.enable_nat_gateway:
                route_args = [aws.ec2.RouteTableRouteArgs(
                    cidr_block="0.0.0.0/0", nat_gateway_id=nat_gateways[i].id,
                )]
            else:
                route_args = []

            priv_rt = aws.ec2.RouteTable(
                create_resource_name(tags_cfg, "rtb", f"private-{i}"),
                vpc_id=vpc.id,
                routes=route_args,
                tags={**tags, "Name": create_resource_name(tags_cfg, "rtb", f"private-{i}")},
                opts=pulumi.ResourceOptions(parent=self),
            )
            private_route_tables.append(priv_rt)

            aws.ec2.RouteTableAssociation(
                create_resource_name(tags_cfg, "rtbassoc", f"private-{i}"),
                subnet_id=private_subnets[i].id,
                route_table_id=priv_rt.id,
                opts=pulumi.ResourceOptions(parent=self),
            )

        public_sg = aws.ec2.SecurityGroup(
            create_resource_name(tags_cfg, "sg", "public"),
            vpc_id=vpc.id,
            description="Public-facing security group",
            ingress=[
                aws.ec2.SecurityGroupIngressArgs(
                    protocol="tcp", from_port=80, to_port=80,
                    cidr_blocks=["0.0.0.0/0"],
                ),
                aws.ec2.SecurityGroupIngressArgs(
                    protocol="tcp", from_port=443, to_port=443,
                    cidr_blocks=["0.0.0.0/0"],
                ),
            ],
            egress=[aws.ec2.SecurityGroupEgressArgs(
                protocol="-1", from_port=0, to_port=0, cidr_blocks=["0.0.0.0/0"],
            )],
            tags={**tags, "Name": create_resource_name(tags_cfg, "sg", "public")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        private_sg = aws.ec2.SecurityGroup(
            create_resource_name(tags_cfg, "sg", "private"),
            vpc_id=vpc.id,
            description="Private-facing security group",
            ingress=[aws.ec2.SecurityGroupIngressArgs(
                protocol="-1", from_port=0, to_port=0,
                security_groups=[public_sg.id],
            )],
            egress=[aws.ec2.SecurityGroupEgressArgs(
                protocol="-1", from_port=0, to_port=0, cidr_blocks=["0.0.0.0/0"],
            )],
            tags={**tags, "Name": create_resource_name(tags_cfg, "sg", "private")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        db_subnet_group = aws.rds.SubnetGroup(
            create_resource_name(tags_cfg, "dbsng", "main"),
            subnet_ids=[s.id for s in private_subnets],
            tags={**tags, "Name": create_resource_name(tags_cfg, "dbsng", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        vpc_endpoints: dict[str, pulumi.Output[str]] = {}
        if network_cfg.enable_vpc_endpoints:
            region = network_cfg.availability_zones[0][:-1]
            for svc in ["s3", "dynamodb", "ecr.api", "ecr.dkr",
                        "logs", "secretsmanager", "sts"]:
                is_gateway = svc in ("s3", "dynamodb")
                ep_type = "Gateway" if is_gateway else "Interface"
                ep = aws.ec2.VpcEndpoint(
                    create_resource_name(tags_cfg, "vpce", svc),
                    vpc_id=vpc.id,
                    service_name=f"com.amazonaws.{region}.{svc}",
                    vpc_endpoint_type=ep_type,
                    subnet_ids=None if is_gateway else [s.id for s in private_subnets],
                    route_table_ids=[rt.id for rt in private_route_tables] if is_gateway else None,
                    security_group_ids=None if is_gateway else [private_sg.id],
                    tags={**tags, "Name": create_resource_name(tags_cfg, "vpce", svc)},
                    opts=pulumi.ResourceOptions(parent=self),
                )
                vpc_endpoints[svc] = ep.id

        if network_cfg.enable_vpc_flow_logs:
            aws.ec2.FlowLog(
                create_resource_name(tags_cfg, "flowlog", "vpc"),
                iam_role_arn=security_outputs.flow_log_role_arn,
                log_destination=security_outputs.vpc_flow_log_group,
                traffic_type="ALL",
                vpc_id=vpc.id,
                log_format=(
                    "${version} ${account-id} ${interface-id} ${srcaddr} "
                    "${dstaddr} ${srcport} ${dstport} ${protocol} ${packets} "
                    "${bytes} ${start} ${end} ${action} ${log-status}"
                ),
                tags={**tags, "Name": create_resource_name(tags_cfg, "flowlog", "vpc")},
                opts=pulumi.ResourceOptions(parent=self),
            )

        self.outputs = VpcOutputs(
            vpc_id=vpc.id,
            vpc_cidr=network_cfg.vpc_cidr,
            public_subnet_ids=[s.id for s in public_subnets],
            private_subnet_ids=[s.id for s in private_subnets],
            intra_subnet_ids=[s.id for s in intra_subnets],
            public_security_group_id=public_sg.id,
            private_security_group_id=private_sg.id,
            database_subnet_group_name=db_subnet_group.name,
            vpc_endpoints=vpc_endpoints,
        )
        self.register_outputs({"outputs": self.outputs})
