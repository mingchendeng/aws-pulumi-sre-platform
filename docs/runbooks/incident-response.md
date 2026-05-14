# 事件响应 Runbook

## Google SRE 标准 - 应急响应

## 严重级别

| 级别 | 描述 | 响应时间 | 通知方式 |
|------|------|----------|----------|
| S1 | 服务宕机，所有用户受影响 | 5 分钟 | 页面告警 + Slack + 邮件 |
| S2 | 服务受损，部分用户受影响 | 15 分钟 | Slack + 邮件 |
| S3 | 性能下降，无用户影响 | 1 小时 | Slack |
| S4 | 小问题，仅界面问题 | 下一个工作日 | 工单 |

## 事件处理流程

```
发现
    │
    ▼
严重性评估
    │
    ├── S1/S2 ──► 组建响应团队
    │                 │
    │                 ▼
    │             宣告事件
    │                 │
    │                 ▼
    │             缓解（优先回滚！）
    │                 │
    │                 ▼
    │             确认恢复
    │                 │
    │                 ▼
    │             事后复盘
    │
    └── S3/S4 ──► 创建工单
                    │
                    ▼
                安排修复
```

## 紧急命令

### 回滚 ECS 服务
```bash
aws ecs update-service \
  --cluster myapp-{环境}-ecs-cluster \
  --service myapp-{环境}-service \
  --task-definition myapp-{环境}:{上一个版本}
```

### 回滚 Pulumi 基础设施
```bash
pulumi stack select {环境}
pulumi destroy --yes          # 销毁整个堆栈
# 或者定向回滚：
pulumi stack --stack {环境}   # 使用 pulumi state 回滚特定资源
```

### 扩容应对负载
```bash
aws ecs update-service \
  --cluster myapp-{环境}-ecs-cluster \
  --service myapp-{环境}-service \
  --desired-count {数量}
```

### RDS 故障转移
```bash
aws rds failover-db-cluster \
  --db-cluster-identifier myapp-{环境}-aurora-cluster
```

### 紧急禁用 WAF
```bash
aws wafv2 update-web-acl \
  --name myapp-{环境}-waf-main \
  --scope REGIONAL \
  --default-action Allow={} \
  --id {waf-id}
```

## 通知模板

### Slack 通知
```
:fire: 事件：{标题}
严重级别：{S1/S2}
影响范围：{受影响内容}
开始时间：{时间}
处理措施：{正在执行的操作}
状态：{调查中/缓解中/已解决}
```

### 状态页面更新
```
我们正在调查关于{问题}的报告。
用户可能遇到{影响}。
我们的团队正在{处理措施}。
下次更新：{时间}
```

## 事件后处理

1. 48 小时内创建事后复盘
2. 审查 SLO 影响
3. 根据经验教训更新 Runbook
4. 跟踪改进事项直至完成
