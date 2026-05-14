package aws.rbac

# IAM 最小权限强制
# Google SRE 标准：每个角色必须有明确的用途定义

default allow = false

# 如果角色被显式列出则允许
allow {
  input.iam_role in known_roles
}

known_roles = {
  "ecs-task-execution",
  "ecs-task",
  "lambda",
  "codebuild",
  "codepipeline",
  "eks-cluster",
  "eks-node",
}

# 阻止使用通配符操作的 Role
deny[msg] {
  some i
  policy = input.inline_policies[i]
  contains(policy.policy, "*")
  msg = sprintf("Role contains wildcard action: %v", [input.resource_name])
}
