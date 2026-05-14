package aws.encryption

# Google 安全标准：所有数据必须在静态和传输中加密

default allow = false

allow {
  input.encryption_enabled == true
  input.kms_key_arn != ""
}

deny[msg] {
  input.resource_type == "s3_bucket"
  not input.encryption_enabled
  msg = sprintf("S3 bucket %v must have encryption enabled", [input.resource_name])
}

deny[msg] {
  input.resource_type == "rds_cluster"
  not input.storage_encrypted
  msg = sprintf("RDS cluster %v must have storage encryption", [input.resource_name])
}

deny[msg] {
  input.resource_type == "elasticache_replication_group"
  not input.at_rest_encryption_enabled
  msg = sprintf("ElastiCache %v must have at-rest encryption", [input.resource_name])
}
