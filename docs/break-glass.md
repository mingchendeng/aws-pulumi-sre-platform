# Break-Glass 紧急访问流程

## Google SRE 标准 - 紧急访问

## 概述

Break-Glass 是一种紧急流程，在以下情况下绕过正常访问控制：
- 主要认证系统不可用
- 关键事件需要立即访问权限
- 值班工程师的访问权限被撤销或过期

## Break-Glass 角色

| 角色 | 人员 | 电话 |
|------|------|------|
| Break-Glass 审批人 | SRE 总监 | +XX-XXX-XXXX |
| Break-Glass 执行人 | SRE 负责人 | +XX-XXX-XXXX |
| 安全联系人 | CISO | +XX-XXX-XXXX |

## 操作流程

### 第一步：确认紧急情况

- 正常访问机制不可用
- 关键事件正在进行中（S1/S2）
- 延迟将导致重大用户影响
- 无法使用标准变更流程

### 第二步：请求审批

通过电话（非 Slack/邮件）联系 Break-Glass 审批人。

所需信息：
- 事件编号
- 使用 Break-Glass 的原因
- 需要访问的资源
- 所需时长
- 回滚计划

### 第三步：执行

```bash
aws sts assume-role \
  --role-arn arn:aws:iam::ACCOUNT:role/BreakGlassRole \
  --role-session-name break-glass-INC-XXXX \
  --duration-seconds 3600
```

### 第四步：审计

每次 Break-Glass 操作都会：
1. 自动记录到 CloudTrail
2. 安全团队在 24 小时内审查
3. 记录在事件事后复盘中
4. 用于改进访问控制自动化

## Break-Glass IAM 角色

定义在 `src/modules/iam.py` 中。

## 自动清理

- 所有 Break-Glass 会话在 1 小时后过期
- AWS Config 规则检测超过 1 小时的活跃 Break-Glass 会话
- 清理失败时向安全团队发送 SNS 告警

## 事件后审查

24 小时内：
1. 安全团队审查所有执行的操作
2. 评估入侵影响
3. 更新访问控制策略
4. 轮换任何暴露的凭据
