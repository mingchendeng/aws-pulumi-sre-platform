import json
import pulumi
import pulumi_aws as aws
from src.types import ComputeConfig, EksOutputs, SecurityOutputs, TagsConfig, VpcOutputs
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


class EksModule(pulumi.ComponentResource):
    def __init__(self, name: str, compute_cfg: ComputeConfig,
                 tags_cfg: TagsConfig, vpc_outputs: VpcOutputs,
                 security_outputs: SecurityOutputs,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:EksModule", name, None, opts)
        tags = create_tags(tags_cfg)

        cluster_role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "eks-cluster"),
            assume_role_policy=json.dumps({
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "eks.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }],
            }),
            managed_policy_arns=[
                "arn:aws:iam::aws:policy/AmazonEKSClusterPolicy",
            ],
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "eks-cluster")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        node_role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "eks-node"),
            assume_role_policy=json.dumps({
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "ec2.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }],
            }),
            managed_policy_arns=[
                "arn:aws:iam::aws:policy/AmazonEKSWorkerNodePolicy",
                "arn:aws:iam::aws:policy/AmazonEKS_CNI_Policy",
                "arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryReadOnly",
            ],
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "eks-node")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        cluster = aws.eks.Cluster(
            create_resource_name(tags_cfg, "eks", "main"),
            role_arn=cluster_role.arn,
            version="1.31",
            vpc_config=aws.eks.ClusterVpcConfigArgs(
                subnet_ids=vpc_outputs.private_subnet_ids,
                security_group_ids=[vpc_outputs.private_security_group_id],
                endpoint_private_access=True,
                endpoint_public_access=False,
            ),
            encryption_config=[aws.eks.ClusterEncryptionConfigArgs(
                provider=aws.eks.ClusterEncryptionConfigProviderArgs(
                    key_arn=security_outputs.kms_key_arn,
                ),
                resources=["secrets"],
            )],
            tags={**tags, "Name": create_resource_name(tags_cfg, "eks", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.eks.NodeGroup(
            create_resource_name(tags_cfg, "eks-ng", "main"),
            cluster_name=cluster.name,
            node_role_arn=node_role.arn,
            subnet_ids=vpc_outputs.private_subnet_ids,
            scaling_config=aws.eks.NodeGroupScalingConfigArgs(
                min_size=compute_cfg.eks_min_size,
                max_size=compute_cfg.eks_max_size,
                desired_size=compute_cfg.eks_desired_size,
            ),
            instance_types=[compute_cfg.eks_instance_type],
            capacity_type="ON_DEMAND",
            disk_size=50,
            tags={**tags, "Name": create_resource_name(tags_cfg, "eks-ng", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        oidc_provider = aws.iam.OpenIdConnectProvider(
            create_resource_name(tags_cfg, "oidc", "eks"),
            url=cluster.identities[0].oidcs[0].issuer,
            client_id_lists=["sts.amazonaws.com"],
            thumbprint_list=[_get_thumbprint()],
            opts=pulumi.ResourceOptions(parent=self),
        )

        kubeconfig = pulumi.Output.all(
            cluster_endpoint=cluster.endpoint,
            cluster_ca=cluster.certificate_authority[0].data,
            cluster_name=cluster.name,
        ).apply(lambda vals: _build_kubeconfig(
            vals["cluster_endpoint"], vals["cluster_ca"], vals["cluster_name"]
        ))

        self.outputs = EksOutputs(
            cluster_name=cluster.name,
            cluster_arn=cluster.arn,
            cluster_endpoint=cluster.endpoint,
            kubeconfig=kubeconfig,
            node_role_arn=node_role.arn,
            oidc_provider_arn=oidc_provider.arn,
        )
        self.register_outputs({"outputs": self.outputs})


def _get_thumbprint() -> str:
    return "9e99a48d996923f1d0327a0c1025cd8f0365744e"


def _build_kubeconfig(endpoint: str, ca_data: str, cluster_name: str) -> str:
    return json.dumps({
        "apiVersion": "v1",
        "kind": "Config",
        "clusters": [{
            "cluster": {
                "server": endpoint,
                "certificate-authority-data": ca_data,
            },
            "name": cluster_name,
        }],
        "contexts": [{
            "context": {"cluster": cluster_name, "user": "iam-user"},
            "name": cluster_name,
        }],
        "current-context": cluster_name,
        "users": [{
            "name": "iam-user",
            "user": {"exec": {
                "apiVersion": "client.authentication.k8s.io/v1beta1",
                "command": "aws",
                "args": ["eks", "get-token", "--cluster-name", cluster_name],
            }},
        }],
    })
