# AWS IaC 框架

基于 **Pulumi** + **Python** 构建的生产级 AWS 基础设施即代码框架，遵循 Google SRE 与 Well-Architected Framework 标准。

## 架构

```
src/
├── __main__.py         # 入口 — 编排所有模块
├── config.py           # 类型化配置加载器
├── types.py            # Python data class 类型定义
├── utils/
│   ├── tags.py         # 标签生成工具
│   ├── naming.py       # 统一命名规则
│   └── helpers.py      # 辅助函数
└── modules/
    ├── vpc.py          # VPC、子网、NAT、端点
    ├── iam.py          # IAM 角色、KMS、WAF
    ├── s3.py           # S3 存储桶、CloudFront CDN
    ├── rds.py          # Aurora RDS、ElastiCache Redis
    ├── ecs.py          # ECS Fargate 集群、ALB
    ├── eks.py          # EKS 集群、节点组
    ├── lambda_.py      # Lambda 函数
    ├── monitoring.py   # CloudWatch 仪表盘、告警
    ├── cicd.py         # CodePipeline、CodeBuild
    ├── healthcheck.py  # Route53 健康检查、Synthetics
    └── slo.py          # SLO 告警与仪表盘
```

## 环境

| 堆栈     | VPC CIDR       | RDS 实例      | ECS 最小/最大 | 用途      |
|----------|----------------|---------------|---------------|-----------|
| `dev`    | 10.0.0.0/18    | db.t4g.small  | 1 / 4         | 开发      |
| `staging`| 10.1.0.0/18    | db.t4g.large  | 2 / 8         | 预发布    |
| `prod`   | 10.2.0.0/16    | db.r6g.large  | 3 / 20        | 生产      |

## 快速开始

```bash
# 1. 前置条件
brew install pulumi
python3 -m pip install -r requirements.txt

# 2. 克隆并配置
git clone <仓库> && cd iac_For_Aws

# 3. 引导远程状态后端
make bootstrap

# 4. 登录远程状态
pulumi login s3://<你的存储桶>

# 5. 初始化堆栈
pulumi stack init dev
pulumi stack init staging
pulumi stack init prod

# 6. 部署
make preview STACK=dev
make up STACK=dev
```

## 常用命令

```bash
make install       # 安装依赖
make lint          # 代码风格检查 (ruff)
make test          # 运行单元测试 (pytest)
make preview       # 预览变更 (STACK=<环境>)
make up            # 部署基础设施
make destroy       # 销毁基础设施
make scan          # Checkov 安全扫描
```

## 安全

- **IAM**: 每个服务（ECS 任务、Lambda、CodeBuild）的最小权限角色
- **KMS**: 客户管理密钥，自动轮转
- **WAF**: AWS 托管规则（Common、SQLi、IP 信誉）+ 速率限制
- **加密**: 静态（KMS）和传输中（TLS）强制加密
- **扫描**: Checkov 集成到 CI/CD 流水线
- **S3**: 阻止公开访问、启用版本控制、SSE-KMS 加密
- **VPC Flow Logs**: 所有 VPC 流量日志记录到 CloudWatch

## CI/CD

基于 AWS CodeCommit + CodePipeline 的 GitOps 工作流：

```
PR → CodeBuild Plan (preview + checkov) → Leader 审批 → Merge → 自动部署
```

详细流程见 [docs/gitops-workflow.md](docs/gitops-workflow.md)

## 命名规则

```
{项目}-{环境}-{资源类型}-{名称}
```

示例：`my-project-dev-vpc-main`、`my-project-prod-sg-rds`

## 标签策略

所有资源自动标记：`Environment`、`Project`、`Owner`、`ManagedBy`、`CreatedAt`
