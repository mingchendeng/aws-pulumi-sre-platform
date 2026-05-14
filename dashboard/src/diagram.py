"""架构拓扑图生成器 — 输出 Mermaid Markdown"""
import os
import json
import subprocess

STACK = os.environ.get("PULUMI_STACK", "dev")


def _get_outputs() -> dict:
    try:
        result = subprocess.run(
            ["pulumi", "stack", "output", "--stack", STACK, "--json"],
            capture_output=True, text=True, check=True,
        )
        return json.loads(result.stdout)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return {}


def generate_mermaid(outputs: dict) -> str:
    lines = [
        "graph TB",
        '  subgraph AWS["AWS Cloud"]',
        '    subgraph VPC["VPC"]',
    ]

    if outputs.get("public_subnet_ids"):
        lines.append('      subgraph Public["Public Subnets"]')
        for i, sid in enumerate(outputs["public_subnet_ids"]):
            lines.append(f'        PubSub{i}["{sid[:20]}..."]')
        lines.append("      end")

    if outputs.get("private_subnet_ids"):
        lines.append('      subgraph Private["Private Subnets"]')
        for i, sid in enumerate(outputs["private_subnet_ids"]):
            lines.append(f'        PrivSub{i}["{sid[:20]}..."]')
        lines.append("      end")

    lines.append("    end")

    if outputs.get("rds_cluster_endpoint"):
        lines.append(f'    RDS["Aurora PostgreSQL\\n{outputs["rds_cluster_endpoint"]}"]')

    if outputs.get("ecs_cluster_name"):
        lines.append(f'    ECS["ECS Fargate\\n{outputs["ecs_cluster_name"]}"]')

    if outputs.get("eks_cluster_name"):
        lines.append(f'    EKS["EKS Cluster\\n{outputs["eks_cluster_name"]}"]')

    if outputs.get("lambda_function_name"):
        lines.append(f'    Lambda["Lambda\\n{outputs["lambda_function_name"]}"]')

    if outputs.get("s3_bucket_name"):
        lines.append(f'    S3["S3 Bucket\\n{outputs["s3_bucket_name"]}"]')

    if outputs.get("sns_topic_arn"):
        lines.append(f'    SNS["SNS Topic\\n{outputs["sns_topic_arn"]}"]')

    if outputs.get("cicd_pipeline_name"):
        lines.append(f'    CICD["CodePipeline\\n{outputs["cicd_pipeline_name"]}"]')

    lines.append("  end")
    return "\n".join(lines)


def main():
    outputs = _get_outputs()
    mermaid = generate_mermaid(outputs)

    output_path = os.path.join(
        os.path.dirname(__file__), "..", "..", "docs", "architecture.mmd"
    )
    with open(output_path, "w") as f:
        f.write(mermaid)
    print(f"Diagram generated: {output_path}")
    print(mermaid)


if __name__ == "__main__":
    main()
