import json
import pulumi
import pulumi_aws as aws
from src.types import SecurityOutputs, StorageConfig, TagsConfig
from src.utils.naming import create_resource_name
from src.utils.tags import create_tags


class S3Module(pulumi.ComponentResource):
    def __init__(self, name: str, storage_cfg: StorageConfig,
                 tags_cfg: TagsConfig, security_outputs: SecurityOutputs,
                 opts: pulumi.ResourceOptions = None):
        super().__init__("iac:module:S3Module", name, None, opts)
        tags = create_tags(tags_cfg)

        bucket = aws.s3.BucketV2(
            create_resource_name(tags_cfg, "s3", "main"),
            bucket=storage_cfg.s3_bucket_name_prefix,
            force_destroy=False,
            tags={**tags, "Name": create_resource_name(tags_cfg, "s3", "main")},
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.s3.BucketAclV2(
            f"{name}-acl",
            bucket=bucket.id,
            acl="private",
            opts=pulumi.ResourceOptions(parent=self, depends_on=[bucket]),
        )

        aws.s3.BucketVersioningV2(
            f"{name}-versioning",
            bucket=bucket.id,
            versioning_configuration=aws.s3.BucketVersioningV2VersioningConfigurationArgs(
                status="Enabled",
            ),
            opts=pulumi.ResourceOptions(parent=self, depends_on=[bucket]),
        )

        aws.s3.BucketServerSideEncryptionConfigurationV2(
            f"{name}-encryption",
            bucket=bucket.id,
            rules=[aws.s3.BucketServerSideEncryptionConfigurationV2RuleArgs(
                apply_server_side_encryption_by_default=(
                    aws.s3.BucketServerSideEncryptionConfigurationV2RuleApplyServerSideEncryptionByDefaultArgs(
                        kms_master_key_id=security_outputs.kms_key_arn,
                        sse_algorithm="aws:kms",
                    )
                ),
            )],
            opts=pulumi.ResourceOptions(parent=self, depends_on=[bucket]),
        )

        aws.s3.BucketPublicAccessBlock(
            f"{name}-public-access-block",
            bucket=bucket.id,
            block_public_acls=True,
            block_public_policy=True,
            ignore_public_acls=True,
            restrict_public_buckets=True,
            opts=pulumi.ResourceOptions(parent=self, depends_on=[bucket]),
        )

        aws.s3.BucketLifecycleConfigurationV2(
            f"{name}-lifecycle",
            bucket=bucket.id,
            rules=[
                aws.s3.BucketLifecycleConfigurationV2RuleArgs(
                    id="expire-old-versions",
                    status="Enabled",
                    noncurrent_version_expiration=(
                        aws.s3.BucketLifecycleConfigurationV2RuleNoncurrentVersionExpirationArgs(
                            noncurrent_days=90,
                        )
                    ),
                ),
                aws.s3.BucketLifecycleConfigurationV2RuleArgs(
                    id="abort-incomplete-multipart",
                    status="Enabled",
                    abort_incomplete_multipart_upload=(
                        aws.s3.BucketLifecycleConfigurationV2RuleAbortIncompleteMultipartUploadArgs(
                            days_after_initiation=7,
                        )
                    ),
                ),
            ],
            opts=pulumi.ResourceOptions(parent=self, depends_on=[bucket]),
        )

        aws.s3.BucketPolicy(
            f"{name}-policy",
            bucket=bucket.id,
            policy=bucket.arn.apply(
                lambda arn: json.dumps({
                    "Version": "2012-10-17",
                    "Statement": [{
                        "Effect": "Deny",
                        "Principal": "*",
                        "Action": "s3:*",
                        "Resource": [f"{arn}/*", arn],
                        "Condition": {
                            "Bool": {"aws:SecureTransport": "false"},
                        },
                    }],
                })
            ),
            opts=pulumi.ResourceOptions(parent=self, depends_on=[bucket]),
        )

        self.bucket_name = bucket.id
        self.bucket_arn = bucket.arn
        self.cloud_front_distribution_id = None
        self.cloud_front_domain_name = None

        if storage_cfg.enable_cloud_front:
            oac = aws.cloudfront.OriginAccessControl(
                create_resource_name(tags_cfg, "oac", "main"),
                name=create_resource_name(tags_cfg, "oac", "main"),
                origin_access_control_origin_type="s3",
                signing_behavior="always",
                signing_protocol="sigv4",
                opts=pulumi.ResourceOptions(parent=self),
            )

            dist = aws.cloudfront.Distribution(
                create_resource_name(tags_cfg, "cf", "main"),
                enabled=True,
                is_ipv6_enabled=True,
                comment=f"CloudFront distribution for {tags_cfg.environment}",
                default_root_object="index.html",
                price_class="PriceClass_100",
                origins=[aws.cloudfront.DistributionOriginArgs(
                    domain_name=bucket.bucket_regional_domain_name,
                    origin_id=bucket.id,
                    origin_access_control_id=oac.id,
                )],
                default_cache_behavior=aws.cloudfront.DistributionDefaultCacheBehaviorArgs(
                    target_origin_id=bucket.id,
                    viewer_protocol_policy="redirect-to-https",
                    allowed_methods=["GET", "HEAD", "OPTIONS"],
                    cached_methods=["GET", "HEAD", "OPTIONS"],
                    forwarded_values=aws.cloudfront.DistributionDefaultCacheBehaviorForwardedValuesArgs(
                        query_string=False,
                        cookies=aws.cloudfront.DistributionDefaultCacheBehaviorForwardedValuesCookiesArgs(
                            forward="none",
                        ),
                    ),
                    min_ttl=0,
                    default_ttl=3600,
                    max_ttl=86400,
                    compress=True,
                ),
                viewer_certificate=aws.cloudfront.DistributionViewerCertificateArgs(
                    cloudfront_default_certificate=True,
                ),
                restrictions=aws.cloudfront.DistributionRestrictionsArgs(
                    geo_restriction=aws.cloudfront.DistributionRestrictionsGeoRestrictionArgs(
                        restriction_type="none",
                    ),
                ),
                tags={**tags, "Name": create_resource_name(tags_cfg, "cf", "main")},
                opts=pulumi.ResourceOptions(parent=self),
            )

            aws.s3.BucketPolicy(
                f"{name}-cf-policy",
                bucket=bucket.id,
                policy=pulumi.Output.all(bucket_arn=bucket.arn, dist_arn=dist.arn).apply(
                    lambda vals: json.dumps({
                        "Version": "2012-10-17",
                        "Statement": [{
                            "Effect": "Allow",
                            "Principal": {"Service": "cloudfront.amazonaws.com"},
                            "Action": "s3:GetObject",
                            "Resource": f"{vals['bucket_arn']}/*",
                            "Condition": {
                                "StringEquals": {
                                    "AWS:SourceArn": vals["dist_arn"],
                                },
                            },
                        }],
                    })
                ),
                opts=pulumi.ResourceOptions(parent=self, depends_on=[bucket, dist]),
            )

            self.cloud_front_distribution_id = dist.id
            self.cloud_front_domain_name = dist.domain_name

        self.register_outputs({
            "bucketName": self.bucket_name,
            "bucketArn": self.bucket_arn,
            "cloudFrontDistributionId": self.cloud_front_distribution_id,
            "cloudFrontDomainName": self.cloud_front_domain_name,
        })
