
from typing import Any


def inspect_json(data: Any) -> dict:
    if isinstance(data, dict):
        return {
            "structure": "object",
            "keys": list(data.keys()),
            "item_count": len(data),
            "original_data": data
        }

    elif isinstance(data, list):
        return {
            "structure": "array",
            "keys": [],
            "item_count": len(data),
            "original_data": data
        }

    else:
        return {
            "structure": "primitive",
            "keys": [],
            "item_count": 1,
            "original_data": data
        }


def describe_structure(data: Any) -> dict:
    if isinstance(data, dict):
        return {
            "type": "object",
            "fields": {
                key: describe_structure(value)
                for key, value in data.items()
            }
        }

    elif isinstance(data, list):
        return {
            "type": "array",
            "length": len(data),
            "items": [
                describe_structure(item)
                for item in data
            ]
        }

    else:
        return {
            "type": type(data).__name__
        }
