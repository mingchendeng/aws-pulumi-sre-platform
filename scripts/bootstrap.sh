#!/bin/bash
set -euo pipefail

echo "=== Pulumi AWS IaC Framework Bootstrap ==="

PROJECT="my-project"
REGION="ap-northeast-1"
BUCKET="${PROJECT}-pulumi-state-$(aws sts get-caller-identity --query Account --output text)"

echo "Creating S3 bucket for Pulumi state: ${BUCKET}"

if aws s3api head-bucket --bucket "${BUCKET}" 2>/dev/null; then
  echo "Bucket already exists: ${BUCKET}"
else
  aws s3api create-bucket \
    --bucket "${BUCKET}" \
    --region "${REGION}" \
    --create-bucket-configuration LocationConstraint="${REGION}"

  aws s3api put-bucket-versioning \
    --bucket "${BUCKET}" \
    --versioning-configuration Status=Enabled

  aws s3api put-public-access-block \
    --bucket "${BUCKET}" \
    --public-access-block-configuration \
      BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

  aws s3api put-bucket-encryption \
    --bucket "${BUCKET}" \
    --server-side-encryption-configuration \
      '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'

  echo "Bucket created: ${BUCKET}"
fi

echo "Creating DynamoDB table for state locking: ${PROJECT}-pulumi-locks"
if aws dynamodb describe-table --table-name "${PROJECT}-pulumi-locks" 2>/dev/null; then
  echo "DynamoDB table already exists"
else
  aws dynamodb create-table \
    --table-name "${PROJECT}-pulumi-locks" \
    --attribute-definitions AttributeName=LockID,AttributeType=S \
    --key-schema AttributeName=LockID,KeyType=HASH \
    --billing-mode PAY_PER_REQUEST \
    --region "${REGION}"

  echo "DynamoDB table created"
fi

echo ""
echo "=== Bootstrap Complete ==="
echo "Backend URL: s3://${BUCKET}"
echo ""
echo "Run the following to configure your Pulumi backend:"
echo "  pulumi login s3://${BUCKET}"
echo "  pulumi stack init dev"
echo "  pulumi stack init staging"
echo "  pulumi stack init prod"
