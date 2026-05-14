package aws.cost

# Google 成本优化：合理调整资源规模，杜绝浪费

default allow = false

# 拒绝在非生产环境使用昂贵的实例类型
deny[msg] {
  input.environment != "prod"
  input.resource_type == "rds_cluster"
  instance_class = input.instance_class
  startswith(instance_class, "db.r")
  msg = sprintf("Non-prod RDS instance should not use memory-optimized class: %v", [instance_class])
}

# 拒绝在开发环境使用昂贵的 ElastiCache
deny[msg] {
  input.environment == "dev"
  input.resource_type == "elasticache_replication_group"
  node_type = input.node_type
  startswith(node_type, "cache.r")
  msg = sprintf("Dev ElastiCache should not use memory-optimized: %v", [node_type])
}

# 要求提供 NAT 网关数量合理性说明
deny[msg] {
  input.resource_type == "nat_gateway"
  input.environment != "prod"
  count > 1
  msg = "Non-prod should have at most 1 NAT Gateway"
}
