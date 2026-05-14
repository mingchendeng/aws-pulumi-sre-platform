import json
import pulumi
import pulumi_aws as aws
from src.types import CicdOutputs, SecurityOutputs, TagsConfig
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


class CicdModule(pulumi.ComponentResource):
    def __init__(self, name: str, tags_cfg: TagsConfig,
                 security_outputs: SecurityOutputs,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:CicdModule", name, None, opts)
        tags = create_tags(tags_cfg)

        repo = aws.codecommit.Repository(
            create_resource_name(tags_cfg, "codecommit", "infra"),
            repository_name=f"{tags_cfg.project}-{tags_cfg.environment}-infra",
            description=f"Infrastructure repository for {tags_cfg.environment}",
            tags={**tags, "Name": create_resource_name(tags_cfg, "codecommit", "infra")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        plan_role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "codebuild-plan"),
            assume_role_policy=json.dumps({
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "codebuild.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }],
            }),
            managed_policy_arns=[
                "arn:aws:iam::aws:policy/AdministratorAccess",
            ],
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "codebuild-plan")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        apply_role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "codebuild-apply"),
            assume_role_policy=json.dumps({
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "codebuild.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }],
            }),
            managed_policy_arns=[
                "arn:aws:iam::aws:policy/AdministratorAccess",
            ],
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "codebuild-apply")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        plan_project = aws.codebuild.Project(
            create_resource_name(tags_cfg, "codebuild", "plan"),
            name=f"{tags_cfg.project}-{tags_cfg.environment}-plan",
            description="Pulumi preview + Checkov scan",
            service_role=plan_role.arn,
            artifacts=aws.codebuild.ProjectArtifactsArgs(type="CODEPIPELINE"),
            environment=aws.codebuild.ProjectEnvironmentArgs(
                compute_type="BUILD_GENERAL1_SMALL",
                image="aws/codebuild/amazonlinux2-x86_64-standard:5.0",
                type="LINUX_CONTAINER",
                privileged_mode=True,
            ),
            source=aws.codebuild.ProjectSourceArgs(
                type="CODEPIPELINE",
                buildspec="buildspec-plan.yml",
            ),
            tags={**tags, "Name": create_resource_name(tags_cfg, "codebuild", "plan")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        apply_project = aws.codebuild.Project(
            create_resource_name(tags_cfg, "codebuild", "apply"),
            name=f"{tags_cfg.project}-{tags_cfg.environment}-apply",
            description="Pulumi up deployment",
            service_role=apply_role.arn,
            artifacts=aws.codebuild.ProjectArtifactsArgs(type="CODEPIPELINE"),
            environment=aws.codebuild.ProjectEnvironmentArgs(
                compute_type="BUILD_GENERAL1_SMALL",
                image="aws/codebuild/amazonlinux2-x86_64-standard:5.0",
                type="LINUX_CONTAINER",
                privileged_mode=True,
            ),
            source=aws.codebuild.ProjectSourceArgs(
                type="CODEPIPELINE",
                buildspec="buildspec-apply.yml",
            ),
            tags={**tags, "Name": create_resource_name(tags_cfg, "codebuild", "apply")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        pipeline_role = aws.iam.Role(
            create_resource_name(tags_cfg, "role", "codepipeline"),
            assume_role_policy=json.dumps({
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "codepipeline.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }],
            }),
            managed_policy_arns=[
                "arn:aws:iam::aws:policy/AdministratorAccess",
            ],
            tags={**tags, "Name": create_resource_name(tags_cfg, "role", "codepipeline")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        pipeline = aws.codepipeline.Pipeline(
            create_resource_name(tags_cfg, "codepipeline", "infra"),
            name=f"{tags_cfg.project}-{tags_cfg.environment}-infra",
            role_arn=pipeline_role.arn,
            artifact_store=aws.codepipeline.PipelineArtifactStoreArgs(
                type="S3",
                location=_create_artifact_bucket(tags_cfg, tags, self),
            ),
            stages=[
                aws.codepipeline.PipelineStageArgs(
                    name="Source",
                    actions=[aws.codepipeline.PipelineStageActionArgs(
                        name="Source",
                        category="Source",
                        owner="AWS",
                        provider="CodeCommit",
                        version="1",
                        configuration={
                            "RepositoryName": repo.repository_name,
                            "BranchName": "main",
                        },
                        output_artifacts=["source_output"],
                    )],
                ),
                aws.codepipeline.PipelineStageArgs(
                    name="Plan",
                    actions=[aws.codepipeline.PipelineStageActionArgs(
                        name="Plan",
                        category="Build",
                        owner="AWS",
                        provider="CodeBuild",
                        version="1",
                        configuration={
                            "ProjectName": plan_project.name,
                        },
                        input_artifacts=["source_output"],
                        output_artifacts=["plan_output"],
                    )],
                ),
                aws.codepipeline.PipelineStageArgs(
                    name="Approval",
                    actions=[aws.codepipeline.PipelineStageActionArgs(
                        name="Approval",
                        category="Approval",
                        owner="AWS",
                        provider="Manual",
                        version="1",
                        configuration={
                            "CustomData": "Leader approval required before apply",
                        },
                    )],
                ),
                aws.codepipeline.PipelineStageArgs(
                    name="Apply",
                    actions=[aws.codepipeline.PipelineStageActionArgs(
                        name="Apply",
                        category="Build",
                        owner="AWS",
                        provider="CodeBuild",
                        version="1",
                        configuration={
                            "ProjectName": apply_project.name,
                        },
                        input_artifacts=["source_output"],
                    )],
                ),
            ],
            tags={**tags, "Name": create_resource_name(tags_cfg, "codepipeline", "infra")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        self.outputs = CicdOutputs(
            repo_name=repo.repository_name,
            build_project_names=[plan_project.name, apply_project.name],
            pipeline_name=pipeline.name,
        )
        self.register_outputs({"outputs": self.outputs})


def _create_artifact_bucket(
    tags_cfg: TagsConfig, tags: dict, parent: pulumi.ComponentResource
) -> pulumi.Output[str]:
    bucket = aws.s3.BucketV2(
        create_resource_name(tags_cfg, "s3", "pipeline-artifacts"),
        force_destroy=True,
        tags={**tags, "Name": create_resource_name(tags_cfg, "s3", "pipeline-artifacts")},
        opts=pulumi.ResourceOptions(parent=parent),
    )
    aws.s3.BucketVersioningV2(
        f"{parent._name}-artifact-versioning",
        bucket=bucket.id,
        versioning_configuration=aws.s3.BucketVersioningV2VersioningConfigurationArgs(
            status="Enabled",
        ),
        opts=pulumi.ResourceOptions(parent=parent),
    )
    return bucket.id
