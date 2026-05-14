# Policy as Code

## Google SRE 标准 - 安全左移

此目录包含 CI/CD 过程中强制执行的策略定义：

- `opa/` - Open Policy Agent (OPA) 策略
- `checkov/` - Checkov 自定义策略
- `sentinel/` - HashiCorp Sentinel 策略（如果使用 HCP）

## 强制检查点

```
提交代码 ──► pre-commit 钩子 ──► PR ──► CI (Checkov + OPA) ──► 应用
   │                                                              │
   │ 安全基线验证                                                   │ Pulumi 策略强制
   ▼                                                              ▼
通过/失败                                                        通过/失败
```

## 当前策略覆盖范围

| 策略 | 工具 | 严重级别 | 自动修复 |
|------|------|----------|----------|
| S3 公开访问已阻止 | Checkov | 高 | 是 |
| EBS 卷加密 | Checkov | 高 | 是 |
| RDS 加密已启用 | Checkov | 高 | 是 |
| VPC Flow Logs 已启用 | Checkov | 中 | 是 |
| 安全组无 0.0.0.0/0 | Checkov | 高 | 否 |
| IAM 策略无通配符 Action | Checkov | 高 | 否 |
| CloudTrail 已启用 | Checkov | 高 | 否 |
| KMS 密钥自动轮转 | Checkov | 中 | 是 |
| 标签必填 | 自定义 | 低 | 警告 |
| 实例类型白名单 | 自定义 | 中 | 否 |

## 运行策略

```bash
# Checkov 扫描
make scan

# OPA 策略检查
opa eval --data policies/opa/ --input plan.json "data.aws.allow"
```
