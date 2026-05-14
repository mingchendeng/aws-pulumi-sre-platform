# GitOps 工作流

## CodeCommit + CodePipeline + 审批门禁

## 工作流概览

```
开发者提交代码
     │
     ▼
CodeCommit 创建 Pull Request
     │
     ├── CodeBuild 自动运行 Plan（preview + checkov）
     │       │
     │       ├── 成功 → PR 评论展示 Plan 结果
     │       └── 失败 → PR 标记失败，需修复
     │
     ▼
Leader 审批 PR（CodeCommit 界面 Approve）
     │
     ├── 拒绝 → 关闭 PR，开发者修改
     └── 批准 → Merge 到目标分支
              │
              ▼
        CodePipeline 自动触发
              │
              ├── Source 阶段：拉取 CodeCommit 代码
              ├── Plan 阶段：pulumi preview + checkov
              ├── Approval 阶段：Leader 手动审批（仅 prod）
              └── Apply 阶段：pulumi up 执行变更
```

## 分支策略

```
main (生产)
  ↑
staging (预发布)
  ↑
dev (开发)
  ↑
feature/* (功能分支)
```

| 分支 | 环境 | 部署方式 | 审批要求 |
|------|------|----------|----------|
| `main` | prod | CodePipeline 自动触发 | PR review + 额外 Approve 门禁 |
| `staging` | staging | CodePipeline 自动触发 | PR review |
| `dev` | dev | CodePipeline 自动触发 | PR review |
| `feature/*` | 无 | 仅 Plan（preview） | 无需 |

## 操作流程

### 1. 克隆仓库

```bash
git clone codecommit::ap-northeast-1://myproject-prod-iac
cd myproject-prod-iac
```

### 2. 创建功能分支

```bash
git checkout -b feature/add-s3-lifecycle
# 修改 Pulumi 代码...
git add .
git commit -m "feat: add S3 lifecycle policy for logs"
git push origin feature/add-s3-lifecycle
```

### 3. 创建 Pull Request

在 AWS CodeCommit 控制台创建 PR：
- Source: `feature/add-s3-lifecycle`
- Destination: `dev`
- CodeBuild 自动运行 `buildspec-plan.yml`

### 4. 查看 Plan 结果

CodeBuild 运行完成后会自动：
1. 在 PR 中评论 Plan 输出摘要
2. 上传完整 Plan 到 S3：`s3://<bucket>/plans/<execution-id>-plan.txt`
3. 上传 Checkov 扫描报告：`s3://<bucket>/scans/<execution-id>-scan.txt`

```bash
# 手动查看最新 Plan 结果
aws s3 ls s3://<bucket>/plans/ --recursive
aws s3 cp s3://<bucket>/plans/<latest-plan> -
```

### 5. Leader 审批

在 CodeCommit PR 界面：
1. Review 代码变更
2. 查看 CodeBuild Plan 结果
3. 确认无安全扫描告警
4. 点击 **Approve** + **Merge**

### 6. 自动部署

Merge 后 CodePipeline 自动触发：
1. **Source**: 拉取最新代码
2. **Plan**: 再次 preview + checkov（双重验证）
3. **Approval**: **仅生产环境需要**，Leader 收到 SNS 通知后审批
4. **Apply**: 执行 `pulumi up`

### 7. 生产环境额外审批

对于 `prod` 环境（main 分支），Pipeline 在 Plan 和 Apply 之间多了一个 **Manual Approval** 阶段：
- 由 SNS 发送审批通知给团队 Leader
- Leader 登录 AWS CodePipeline 控制台点击 Approve
- 或通过 AWS CLI：

```bash
aws codepipeline put-approval-result \
  --pipeline-name myproject-prod-iac-main \
  --stage-name Approval \
  --action-name LeaderApproval \
  --token <approval-token> \
  --result summary="Approved",status="Approved"
```

## CI/CD 流水线架构

```
                        ┌─────────────────────┐
                        │   CodeCommit Repo    │
                        │  myproject-env-iac   │
                        └──────────┬──────────┘
                                   │ push / merge
                                   ▼
                        ┌─────────────────────┐
                        │  CloudWatch Event    │
                        │  (trigger on push)   │
                        └──────────┬──────────┘
                                   │
                                   ▼
                        ┌─────────────────────┐
                        │    CodePipeline      │
                        │                     │
               ┌───────┤  Source (CodeCommit) ├───────┐
               │       └──────────┬──────────┘       │
               │                  │ source_output     │
               ▼                  ▼                   ▼
     ┌─────────────────┐   ┌──────────────────┐
     │  Plan (CodeBuild)│   │ pulumi preview   │
     │  + checkov scan  │   │ + security scan  │
     └────────┬─────────┘   └──────────────────┘
              │
              ▼
     ┌─────────────────┐
     │ Approval (手动)  │ ← SNS 通知 Leader（仅 prod）
     └────────┬─────────┘
              │ approved
              ▼
     ┌─────────────────┐
     │ Apply (CodeBuild)│  pulumi up --yes
     └─────────────────┘
```

## IAM 权限

Pipeline 执行时使用 CodeBuild 服务角色，具备：
- AWS 资源完全管理权限
- Pulumi 状态读写权限
- CodeCommit 代码读取权限
- S3 制品读写权限
- SNS 通知发布权限

## Secret 管理

敏感信息通过 **AWS Systems Manager Parameter Store** 存储：
- `/pulumi/access-token` - Pulumi Cloud token
- `/pulumi/config-passphrase` - Pulumi 加密配置密码

CodeBuild 在构建时自动注入这些参数：
```yaml
env:
  parameter-store:
    PULUMI_ACCESS_TOKEN: /pulumi/access-token
    PULUMI_CONFIG_PASSPHRASE: /pulumi/config-passphrase
```

## 故障处理

| 问题 | 处理方式 |
|------|----------|
| Plan 失败 | 检查 CodeBuild 日志，修复代码后重新推送 |
| Security Scan 告警 | 修复安全配置或确认风险后添加 Checkov skip |
| Approve 超时 | Leader 在 CodePipeline 控制台手动 Approve |
| Apply 失败 | 检查 CloudFormation 错误，回滚到上一个已知良好状态 |
| Pipeline 卡住 | 检查 CodePipeline 控制台，查看具体阶段错误 |
