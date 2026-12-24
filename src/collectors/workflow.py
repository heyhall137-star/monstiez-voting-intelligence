
import re
from typing import Any

from src.collectors.pagination import collect_paginated, get_value


def matches_filter(
    record: dict[str, Any],
    filter_config: dict[str, Any]
) -> bool:
    """Check a record against a configuration-defined filter."""

    field = filter_config["field"]
    value = record.get(field)

    if value is None:
        return False

    if "contains" in filter_config:
        return filter_config["contains"] in str(value)

    if "equals" in filter_config:
        return value == filter_config["equals"]

    return False


def extract_identifier(
    record: dict[str, Any],
    path: str,
    pattern: str | None = None
) -> str | None:
    """Extract an identifier using a configured JSON path and regex."""

    try:
        value = get_value(record, path)
    except (KeyError, TypeError):
        return None

    if value is None:
        return None

    value = str(value)

    if pattern:
        match = re.search(pattern, value)

        if not match:
            return None

        return match.group(1)

    return value


def discover_campaigns(
    client,
    workflow_config: dict[str, Any]
) -> dict[str, Any]:
    """Discover campaign cards using platform workflow configuration."""

    list_endpoint = workflow_config["list_endpoint"]

    # Collect listing records through the configured endpoint.
    collection = collect_paginated(client, list_endpoint)

    records = collection["records"]

    filter_config = workflow_config.get("filter", {})
    identifiers = workflow_config["identifiers"]

    discovered = []
    skipped = []

    for record in records:

        # Ignore records that do not match the configured filter.
        if not matches_filter(record, filter_config):
            continue

        campaign_id = extract_identifier(
            record,
            identifiers["campaign_id_path"]
        )

        template_id = extract_identifier(
            record,
            identifiers["template_url_path"],
            identifiers.get("template_id_pattern")
        )

        reasons = []

        if not campaign_id:
            reasons.append("Missing campaign ID")

        if not template_id:
            reasons.append("Missing template ID")

        if reasons:
            skipped.append({
                "record": record,
                "reasons": reasons
            })
            continue

        discovered.append({
            "campaign_id": campaign_id,
            "template_id": template_id,
            "card_type": record.get("type"),
            "title": record.get("title"),
            "raw_card": record
        })

    return {
        "discovered": discovered,
        "skipped": skipped,
        "total_records": len(records),
        "total_discovered": len(discovered),
        "total_skipped": len(skipped),
        "raw_pages": collection["raw_pages"]
    }


import time


def fetch_campaign_resources(
    client,
    campaign: dict[str, Any],
    workflow_config: dict[str, Any]
) -> dict[str, Any]:
    """Fetch details and voting options using configured endpoints."""

    results = {
        "campaign_id": campaign["campaign_id"],
        "template_id": campaign["template_id"],
        "details": None,
        "options": None,
        "errors": []
    }

    delay = workflow_config.get("request_delay_ms", 0) / 1000

    for resource_name in ("details", "options"):

        resource_config = workflow_config.get(resource_name)

        if not resource_config:
            continue

        endpoint = resource_config["endpoint"]
        parameter_name = resource_config["path_parameter"]

        if delay:
            time.sleep(delay)

        try:
            response = client.request(
                endpoint,
                path_parameters={
                    parameter_name: campaign["template_id"]
                }
            )

            results[resource_name] = response

        except Exception as error:
            results["errors"].append({
                "resource": resource_name,
                "endpoint": endpoint,
                "error": str(error)
            })

    return results
