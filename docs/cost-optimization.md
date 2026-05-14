# 成本优化策略

## Google Cloud Well-Architected Framework - 成本支柱

## 预算结构

| 预算 | 金额 | 告警阈值 | 范围 |
|------|------|----------|------|
| 开发 | $500/月 | 50%、80%、100% | dev 堆栈 |
| 预发布 | $1,000/月 | 50%、80%、100% | staging 堆栈 |
| 生产 | $5,000/月 | 50%、75%、90%、100% | prod 堆栈 |
| 总计 | $6,500/月 | 50%、80%、100% | 所有账户 |

## 资源规格调整计划

每季度审查资源规格：

| 资源 | 开发 | 预发布 | 生产 | 审查周期 |
|------|------|--------|------|----------|
| ECS 任务 | t4g.small | t4g.small | t4g.medium | 每季 |
| EKS 节点 | t3.medium | t3.medium | t3.large | 每季 |
| RDS | db.t4g.small | db.t4g.large | db.r6g.large | 每季 |
| ElastiCache | cache.t4g.micro | cache.t4g.small | cache.r6g.large | 每季 |
| NAT 网关 | 1（dev） | 1（staging） | 3（prod） | 每季 |

## 自动清理策略

| 资源 | 清理策略 | 时间窗口 |
|------|----------|----------|
| 孤立的 EBS 卷 | 未挂载自动删除 | 7 天 |
| 未使用的 EIP | 未关联自动释放 | 24 小时 |
| 旧 ECR 镜像 | 保留最近 90 天 | 每日 |
| 过期快照 | 删除超过 30 天 | 每日 |
| 未标记资源 | 标记或删除（报告） | 每周 |

## 节省建议

1. **预留实例**：为生产 RDS 购买 1 年 RI（节省 30%）
2. **Savings Plans**：为稳定的 ECS/EKS 使用量购买计算节约计划（节省 20%）
3. **Graviton 迁移**：尽可能使用 ARM/Graviton 实例（节省 10-20%）
4. **NAT 网关**：在开发环境使用 NAT 实例或 VPC 端点降低 NAT 网关成本

## 成本异常检测

AWS Budgets + 自定义告警：
- 日支出 > 日均 2 倍 → Slack 告警
- 周支出 > 周预算 1.5 倍 → 页面 SRE
- 月支出 > 月预算 90% → 警告
- 资源数量突增 > 50% → 调查工单

## 成本分配标签

所有资源标记：
- `Environment`：dev/staging/prod
- `Project`：my-project
- `Owner`：platform-team
- `CostCenter`：从环境派生

## 月度浪费削减清单

- [ ] 识别空闲资源（EC2、RDS、负载均衡器）
- [ ] 审查各可用区 NAT 网关成本
- [ ] 检查未使用的 EBS 快照
- [ ] 审查 CloudWatch 日志组保留期
- [ ] 检查过大规格的实例
- [ ] 审查数据传输成本
- [ ] 审计未使用的弹性 IP
