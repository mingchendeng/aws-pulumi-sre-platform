from src.types import TagsConfig


def create_resource_name(tags: TagsConfig, resource_type: str, name: str) -> str:
    return f"{tags.project}-{tags.environment}-{resource_type}-{name}"


def prefix_with_project(tags: TagsConfig, name: str) -> str:
    return f"{tags.project}-{tags.environment}-{name}"
