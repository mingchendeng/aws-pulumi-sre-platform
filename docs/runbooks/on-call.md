# 值班 Runbook

## Google SRE 标准 - 事件管理

## 排班

- **轮换周期**：每周（周一→周一）
- **团队规模**：至少 8 名工程师参与轮换
- **主值班**：1 名工程师（响应页面告警）
- **副值班**：1 名工程师（升级支持）

## 交接班清单

每周一上午 10:00 本地时间：

- [ ] 审查上周未关闭事件
- [ ] 审查进行中的变更请求
- [ ] 检查仪表盘容量/红色告警
- [ ] 确认值班工具正常工作
- [ ] 更新 Slack 状态为值班中
- [ ] 审查任何活跃的 Runbook 更新

## 升级路径

```
响应人（主值班）── 5 分钟未响应 ──► 副值班
    │                                        │
    │                                        ▼
    │                                  团队负责人
    │                                        │
    ▼                                        ▼
工程经理 ──────────────────────────── 工程副总裁
```

## 工具

| 工具 | 地址 | 用途 |
|------|------|------|
| PagerDuty | https://myapp.pagerduty.com | 告警 |
| Grafana | https://grafana.myapp.com | 仪表盘 |
| AWS 控制台 | https://console.aws.amazon.com | AWS 管理 |
| Pulumi Cloud | https://app.pulumi.com | IaC 状态 |

## 常见告警与响应

### 1. ECS CPU/内存过高
```bash
# 检查受影响的服务
aws ecs list-tasks --cluster myapp-prod-ecs-cluster --service myapp-prod-service

# 检查日志
aws logs filter-log-events \
  --log-group-name /ecs/myapp-prod-service \
  --filter-pattern "ERROR" \
  --limit 50
```

### 2. RDS 连接数突增
```bash
# 检查连接数
aws rds describe-db-clusters \
  --db-cluster-identifier myapp-prod-aurora-cluster \
  --query 'DBClusters[0].DatabaseConnections'

# 终止长时间运行查询（使用 RDS 查询编辑器或 psql 连接）
```

### 3. ALB 5XX 突增
```bash
# 检查目标组健康状态
aws elbv2 describe-target-health \
  --target-group-arn {目标组ARN}

# 检查 S3 中的 ALB 访问日志
aws s3 ls s3://myapp-prod-s3-main/ALB-logs/
```

## 值班健康指南

- **每班最多处理 2 个事件**，超过则触发升级
- **适当休息**——感到压力时主动轮换
- **寻求支持**——疲劳时不要排查问题，请求协助
- **提前交接**——如果任务过重，尽早寻求帮助
