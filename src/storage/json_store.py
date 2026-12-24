
import json
from pathlib import Path
from typing import Any


def save_json(
    data: Any,
    output_path: str | Path,
    indent: int = 2
) -> Path:
    """
    Save any JSON-serializable data to a JSON file.

    Creates parent directories automatically.
    Returns the final file path.
    """

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=indent
        )

    return path
