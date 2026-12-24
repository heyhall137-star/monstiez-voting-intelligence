
import json
from pathlib import Path
from typing import Any


def flatten_scalars(value: Any, prefix: str = "") -> list[str]:
    """Extract scalar fields from nested objects, excluding arrays."""
    parts = []

    if isinstance(value, dict):
        for key, child in value.items():
            path = f"{prefix}.{key}" if prefix else key
            parts.extend(flatten_scalars(child, path))

    elif isinstance(value, list):
        return parts

    elif value is not None:
        parts.append(f"{prefix}: {value}")

    return parts


def create_document(
    content: Any,
    source_file: str,
    json_path: str,
    parent_context: str = ""
) -> dict:
    return {
        "source_file": source_file,
        "json_path": json_path,
        "content": "\n".join(flatten_scalars(content)),
        "context": parent_context,
        "original_data": content
    }


def walk_json(
    value: Any,
    source_file: str,
    json_path: str,
    inherited_context: str = "",
    create_current_document: bool = True
) -> list[dict]:
    documents = []

    if isinstance(value, list):
        for index, item in enumerate(value):
            if isinstance(item, (dict, list)):
                documents.extend(
                    walk_json(
                        item,
                        source_file,
                        f"{json_path}[{index}]",
                        inherited_context,
                        True
                    )
                )
        return documents

    if not isinstance(value, dict):
        return documents

    own_content = "\n".join(flatten_scalars(value))

    if create_current_document:
        documents.append(
            create_document(
                value,
                source_file,
                json_path,
                inherited_context
            )
        )

    current_context = "\n".join(
        part for part in [inherited_context, own_content] if part
    )

    for key, child in value.items():
        child_path = f"{json_path}.{key}"

        if isinstance(child, dict):
            documents.extend(
                walk_json(
                    child,
                    source_file,
                    child_path,
                    current_context,
                    False
                )
            )

        elif isinstance(child, list):
            documents.extend(
                walk_json(
                    child,
                    source_file,
                    child_path,
                    current_context,
                    False
                )
            )

    return documents


def load_json_documents(file_path: str) -> list[dict]:
    path = Path(file_path)

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return walk_json(data, str(path), "$")
