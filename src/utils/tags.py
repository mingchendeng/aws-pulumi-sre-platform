from datetime import date
from typing import Dict
from src.types import TagsConfig


def create_tags(config: TagsConfig) -> Dict[str, str]:
    return {
        "Environment": config.environment,
        "Project": config.project,
        "Owner": config.owner,
        "ManagedBy": config.managed_by,
        "CreatedAt": date.today().isoformat(),
    }
