
from datetime import datetime, timezone

from src.collectors.registry import load_platform_config
from src.collectors.http_client import APIClient
from src.collectors.workflow import (
    discover_campaigns,
    fetch_campaign_resources
)
from src.storage.json_store import save_json


config = load_platform_config("mnet")
client = APIClient(config)

workflow_config = config["workflows"]["collect_votes"]

timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

# Discover campaigns.
discovery = discover_campaigns(client, workflow_config)

print("Discovered campaigns:", discovery["total_discovered"])

# Preserve original vote-tab responses.
save_json(
    discovery["raw_pages"],
    f"data/raw/mnet/vote_tab_{timestamp}.json"
)

manifest = []

# Retrieve and preserve details and options.
for index, campaign in enumerate(discovery["discovered"], start=1):

    print(
        f"\nCollecting {index}/{discovery['total_discovered']}: "
        f"{campaign['title']}"
    )

    result = fetch_campaign_resources(
        client,
        campaign,
        workflow_config
    )

    campaign_files = {
        "details": None,
        "options": None
    }

    for resource_name in ("details", "options"):

        response = result[resource_name]

        if response is None:
            continue

        output_path = (
            f"data/raw/mnet/{resource_name}/"
            f"{campaign['template_id']}_{timestamp}.json"
        )

        saved_path = save_json(response, output_path)

        campaign_files[resource_name] = str(saved_path)

    manifest.append({
        "campaign_id": campaign["campaign_id"],
        "template_id": campaign["template_id"],
        "card_type": campaign["card_type"],
        "title": campaign["title"],
        "details_file": campaign_files["details"],
        "options_file": campaign_files["options"],
        "errors": result["errors"]
    })


# Save collection manifest.
manifest_path = save_json(
    {
        "platform": "mnet",
        "collected_at": timestamp,
        "total_discovered": discovery["total_discovered"],
        "total_skipped": discovery["total_skipped"],
        "campaigns": manifest
    },
    f"data/raw/mnet/manifests/collection_{timestamp}.json"
)

print("\nCollection completed!")
print("Manifest:", manifest_path)
print("Campaigns:", len(manifest))
print("Successful:", sum(
    1 for item in manifest
    if item["details_file"] and item["options_file"]
))
print("With errors:", sum(
    1 for item in manifest if item["errors"]
))
