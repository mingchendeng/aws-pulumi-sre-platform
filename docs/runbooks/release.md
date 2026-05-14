# 发布工程 Runbook

## Google SRE 标准 - 渐进式交付

## 发布阶段

```
功能分支
    │ PR + CI
    ▼
开发环境（自动部署）
    │ 自动化测试
    ▼
预发布环境（自动部署）
    │ 集成测试 + 安全扫描
    ▼
生产金丝雀（5% 流量，15 分钟）
    │ 健康检查
    ▼
生产滚动发布（25% → 50% → 100%）
    │ 监控
    ▼
发布完成
```

## 金丝雀条件

| 检查项 | 条件 | 时间窗口 |
|--------|------|----------|
| 错误率 | 增幅 < 0.1% | 5 分钟 |
| 延迟 p99 | 增幅 < 100ms | 5 分钟 |
| CPU/内存 | 增幅 < 10% | 5 分钟 |
| 业务指标 | 无退化 | 金丝雀期间 |

## 回滚标准

满足以下**任一**条件立即回滚：
- 错误率高于基线 0.5% 以上
- 延迟 p99 高于基线 200ms 以上
- 任意 SLO 燃烧率超过 10 倍
- 告警疲劳显著增加

## 发布审批矩阵

| 环境 | 要求 | 审批人 |
|------|------|--------|
| 开发 | CI 通过 | 自动化 |
| 预发布 | CI + 集成测试 + 安全扫描 | 自动化 |
| 生产 | 以上全部 + 变更申请 | SRE 团队负责人 |

## 自动发布流水线

```yaml
# .github/workflows/deploy.yml
name: 部署
on:
  push:
    branches: [dev, staging, main]

jobs:
  canary:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pulumi up --stack canary --yes --skip-preview
      - run: sleep 900 # 15 分钟观察期
      - run: pulumi up --stack prod --yes --skip-preview
```

## 版本策略

- **镜像标签**：`{提交SHA}-{构建编号}`
- **Git 标签**：`v{YYYYMMDD}.{构建编号}`
- **Pulumi 堆栈**：按环境命名（dev/staging/prod）

## 发布后任务

- [ ] 确认仪表盘显示预期指标
- [ ] 确认日志正常推送
- [ ] 检查错误预算消耗
- [ ] 使用新版本更新服务目录
- [ ] 在 Slack 中通知团队
