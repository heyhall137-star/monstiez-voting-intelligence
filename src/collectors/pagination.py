
from typing import Any

from src.collectors.http_client import APIClient


def get_value(data: Any, path: str) -> Any:
    """Read a simple JSON path such as $.data."""

    if path == "$":
        return data

    current = data

    for part in path.removeprefix("$.").split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(f"JSON path not found: {path}")

        current = current[part]

    return current

def flatten_grouped_records(data: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Flatten records grouped by date while preserving the group date.
    """

    records = []

    for group_date, items in data.items():
        if not isinstance(items, list):
            raise ValueError(
                f"Expected a list for group '{group_date}'."
            )

        for item in items:
            if not isinstance(item, dict):
                raise ValueError(
                    f"Expected an object in group '{group_date}'."
                )

            record = item.copy()
            record["_source_group_date"] = group_date
            records.append(record)

    return records
    
def collect_page_number(
    client: APIClient,
    endpoint_name: str,
    pagination: dict[str, Any]
) -> dict[str, Any]:

    request_config = pagination["request"]
    response_config = pagination["response"]
    limits = pagination.get("limits", {})

    page_parameter = request_config["page_parameter"]
    page_size_parameter = request_config["page_size_parameter"]
    page_size = request_config["page_size"]

    start_page = request_config.get("start_page", 1)
    max_pages = limits.get("max_pages", 100)

    records_path = response_config["records_path"]
    last_page_path = response_config["last_page_path"]

    all_records = []
    raw_pages = []

    page = start_page
    last_page = None

    while len(raw_pages) < max_pages:

        print(f"Fetching page {page}...")

        response = client.request(
            endpoint_name,
            query_parameters={
                page_parameter: page,
                page_size_parameter: page_size
            }
        )

        raw_pages.append(response)

        records = get_value(response, records_path)

        if isinstance(records, dict):
            records = flatten_grouped_records(records)

        elif not isinstance(records, list):
            raise ValueError(
                "Expected a list or a dictionary of grouped records."
            )

        all_records.extend(records)
        
        last_page = get_value(response, last_page_path)

        print(f"Received {len(records)} records.")

        if page >= last_page:
            break

        page += 1

    if last_page is not None and page < last_page:
        raise RuntimeError("Collection stopped before the last page.")

    return {
        "records": all_records,
        "raw_pages": raw_pages,
        "pages_collected": len(raw_pages),
        "last_page": last_page
    }


def collect_cursor(
    client: APIClient,
    endpoint_name: str,
    pagination: dict[str, Any]
) -> dict[str, Any]:

    request_config = pagination["request"]
    response_config = pagination["response"]
    limits = pagination.get("limits", {})

    cursor_parameter = request_config["cursor_parameter"]
    cursor = request_config.get("start_cursor")

    max_pages = limits.get("max_pages", 100)

    records_path = response_config["records_path"]
    has_more_path = response_config["has_more_path"]
    next_cursor_path = response_config["next_cursor_path"]

    all_records = []
    raw_pages = []

    for page in range(1, max_pages + 1):

        print(f"Fetching page {page}...")

        query_parameters = {}

        if cursor is not None:
            query_parameters[cursor_parameter] = cursor

        response = client.request(
            endpoint_name,
            query_parameters=query_parameters
        )

        raw_pages.append(response)

        records = get_value(response, records_path)

        if not isinstance(records, list):
            raise ValueError("Expected a list of records.")

        all_records.extend(records)

        has_more = get_value(response, has_more_path)

        print(f"Received {len(records)} records.")

        if not has_more:
            break

        next_cursor = get_value(response, next_cursor_path)

        if not next_cursor or next_cursor == cursor:
            raise RuntimeError(
                "API indicates more pages, but the next cursor "
                "is missing or unchanged."
            )

        cursor = next_cursor

    else:
        raise RuntimeError(
            f"Reached maximum page limit: {max_pages}. "
            "More records may remain."
        )

    return {
        "records": all_records,
        "raw_pages": raw_pages,
        "pages_collected": len(raw_pages),
        "last_page": None
    }


def collect_paginated(
    client: APIClient,
    endpoint_name: str
) -> dict[str, Any]:

    endpoint = client.config["endpoints"][endpoint_name]
    pagination = endpoint["response"]["pagination"]

    pagination_type = pagination["type"]

    if pagination_type == "page_number":
        return collect_page_number(
            client,
            endpoint_name,
            pagination
        )

    if pagination_type == "cursor":
        return collect_cursor(
            client,
            endpoint_name,
            pagination
        )

    raise NotImplementedError(
        f"Unsupported pagination type: {pagination_type}"
    )
