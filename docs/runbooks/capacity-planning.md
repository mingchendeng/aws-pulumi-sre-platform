# 容量规划 Runbook

## Google SRE 标准 - N+2 容量

## 原则

1. **N+2 容量**：始终保持可同时丢失 2 个实例/可用区的容量
2. **数据驱动**：所有容量决策基于实测利用率，而非直觉
3. **主动规划**：每季度规划容量，每月审查
4. **自动化**：尽可能使用预测性扩展

## 当前容量基线

| 资源 | 当前最大值 | N+2 目标 | 月增长率 | 下次审查 |
|------|-----------|----------|----------|----------|
| ECS 任务 | 20（生产） | 30 | +5% | 每月 |
| EKS 节点 | 10（生产） | 15 | +3% | 每月 |
| RDS 存储 | 500GB（生产） | 750GB | +2% | 每月 |
| ElastiCache | r6g.large（3 节点） | r6g.xlarge | +5% | 每月 |

## 预测性扩展配置

### ECS 服务自动扩展
```python
# 在 ecs.py 中配置
aws.appautoscaling.Target(
    "ecs-scale-target",
    service_namespace="ecs",
    scalable_dimension="ecs:service:DesiredCount",
    resource_id=f"service/{cluster_name}/{service_name}",
    min_capacity=compute_cfg.ecs_min_capacity,
    max_capacity=compute_cfg.ecs_max_capacity,
)

aws.appautoscaling.Policy(
    "ecs-scale-policy",
    service_namespace="ecs",
    scalable_dimension="ecs:service:DesiredCount",
    resource_id=f"service/{cluster_name}/{service_name}",
    policy_type="TargetTrackingScaling",
    target_tracking_scaling_policy_configuration={
        "predefined_metric_specification": {
            "predefined_metric_type": "ECSServiceAverageCPUUtilization",
        },
        "target_value": 70,
        "scale_in_cooldown": 300,
        "scale_out_cooldown": 60,
    },
)
```

## 压测流程

### 年度压测时间线
```
第 1 月：基线测量
第 2 月：峰值流量模拟
第 3 月：故障场景测试
第 4 月：容量审查与调整
```

### 关键验证指标
- 最大可持续 RPS
- 负载下的 p50/p99/p999 延迟
- 数据库连接池饱和度
- 容器内存压力
- RDS 磁盘 IOPS

### 压测工具
```bash
# 使用 artillery 进行 HTTP 压测
npm install -g artillery

artillery run loadtest.yml \
  --target https://api.{环境}.myapp.com \
  --record
```

## 监控阈值

| 指标 | 警告 | 严重 | 处理措施 |
|------|------|------|----------|
| ECS CPU | > 60% 持续 5 分钟 | > 80% 持续 5 分钟 | 扩展 + 审查 |
| ECS 内存 | > 70% 持续 5 分钟 | > 85% 持续 5 分钟 | 检查内存泄漏 |
| RDS 连接数 | > 最大值的 70% | > 最大值的 85% | 增加 max_connections |
| RDS 存储 | 剩余 < 20% | 剩余 < 10% | 增加存储（无停机） |
| ElastiCache CPU | > 60% 持续 5 分钟 | > 80% | 升级节点规格 |
| ALB 5XX 率 | > 1% 持续 5 分钟 | > 3% 持续 5 分钟 | 立即调查 |

## 季度容量审查

1. 审查所有服务的利用率趋势
2. 与增长预测对比
3. 调整自动扩展限制
4. 审查预留容量 / Savings Plans
5. 记录容量决策
6. 更新本 Runbook
