
import json
from pathlib import Path
from typing import Any


# Locate the project root, regardless of where Python is run.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
PLATFORM_CONFIG_DIR = PROJECT_ROOT / "config" / "platforms"


def list_platforms() -> list[str]:
    """Return IDs of all available platform configuration files."""

    if not PLATFORM_CONFIG_DIR.exists():
        return []

    return sorted(
        file.stem
        for file in PLATFORM_CONFIG_DIR.glob("*.json")
    )


def load_platform_config(platform_id: str) -> dict[str, Any]:
    """Load and validate a platform configuration."""

    if not platform_id.replace("_", "").isalnum():
        raise ValueError(f"Invalid platform ID: {platform_id}")

    config_path = PLATFORM_CONFIG_DIR / f"{platform_id}.json"

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Platform configuration not found: {platform_id}"
        )

    with config_path.open("r", encoding="utf-8") as file:
        config = json.load(file)

    required_sections = [
        "platform",
        "authentication",
        "defaults",
        "endpoints",
        "workflows",
        "mappings"
    ]

    for section in required_sections:
        if section not in config:
            raise ValueError(
                f"Missing required section '{section}' "
                f"in {platform_id}.json"
            )

    if config["platform"].get("id") != platform_id:
        raise ValueError(
            f"Platform ID mismatch in {platform_id}.json"
        )

    return config
