# 灾难恢复 Runbook

## Google SRE 标准 - 业务连续性

## 恢复目标

| 指标 | 目标 |
|------|------|
| RTO（恢复时间目标） | 4 小时 |
| RPO（恢复点目标） | 15 分钟 |
| 数据丢失容忍度 | < 15 分钟事务 |

## 故障场景

### 1. 单可用区故障

**影响**：部分容量损失，无数据丢失。

**自动恢复**：
- ECS 任务重新调度到健康可用区
- Aurora 自动故障转移到健康可用区的读取节点
- ALB 停止向故障可用区路由
- ElastiCache 自动故障转移（如果启用多可用区）

**手动步骤**：
```bash
# 确认故障转移
aws rds describe-db-clusters \
  --db-cluster-identifier myapp-{环境}-aurora-cluster \
  --query 'DBClusters[0].Status'

# 确认 ECS 任务已重新分配
aws ecs list-tasks \
  --cluster myapp-{环境}-ecs-cluster \
  --desired-status RUNNING

# 按需增加期望任务数
aws ecs update-service \
  --cluster myapp-{环境}-ecs-cluster \
  --service myapp-{环境}-service \
  --desired-count {当前 * 1.5}
```

### 2. 全区域故障

**影响**：服务完全中断。

**恢复**：部署到备用区域（us-west-2）。

```bash
# 步骤 1：在灾难恢复区域部署 Pulumi 堆栈
aws configure set region us-west-2
pulumi stack select {环境}
pulumi up --yes

# 步骤 2：从跨区域快照恢复 RDS
aws rds restore-db-cluster-from-snapshot \
  --db-cluster-identifier myapp-{环境}-dr \
  --snapshot-identifier myapp-{环境}-{最新快照} \
  --engine aurora-postgresql \
  --engine-version 16.4 \
  --vpc-security-group-ids {安全组ID}

# 步骤 3：Route53 故障转移
aws route53 change-resource-record-sets \
  --hosted-zone-id {区域ID} \
  --change-batch '{
    "Changes": [{
      "Action": "UPSERT",
      "ResourceRecordSet": {
        "Name": "api.myapp.com",
        "Type": "A",
        "AliasTarget": {
          "HostedZoneId": "{灾难恢复ALB区域ID}",
          "DNSName": "{灾难恢复ALB域名}",
          "EvaluateTargetHealth": true
        }
      }
    }]
  }'
```

### 3. 数据损坏 / 意外删除

**恢复**：从备份恢复。

```bash
# RDS 时间点恢复
aws rds restore-db-cluster-to-point-in-time \
  --source-db-cluster-identifier myapp-{环境}-aurora-cluster \
  --db-cluster-identifier myapp-{环境}-pitr-restore \
  --restore-to-time UTC_TIMESTAMP \
  --use-latest-restorable-time

# S3 版本恢复
aws s3api list-object-versions \
  --bucket myapp-{环境}-s3-main \
  --prefix deleted-folder/

aws s3api get-object \
  --bucket myapp-{环境}-s3-main \
  --key deleted-file \
  --version-id {版本ID} \
  restored-file
```

## 备份验证

| 资源 | 备份类型 | 频率 | 保留期 | 验证方式 |
|------|----------|------|--------|----------|
| RDS/Aurora | 自动快照 | 每日 | 35 天（生产） | 每季恢复测试 |
| ElastiCache | 手动快照 | 每日 | 14 天 | 不适用 |
| S3 | 跨区域复制 | 实时 | 无限制 | 每季验证 |
| ECR 镜像 | 标签镜像 | 每次发布 | 90 天 | 无需删除保护 |

## 灾难恢复演练计划

- **每季**：桌面演练
- **每半年**：完整灾难恢复测试（区域故障转移）
- **每年**：灾难恢复计划审查与更新
