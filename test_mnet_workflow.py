
from src.collectors.registry import load_platform_config
from src.collectors.http_client import APIClient
from src.collectors.workflow import (
    discover_campaigns,
    fetch_campaign_resources
)


config = load_platform_config("mnet")
client = APIClient(config)

workflow_config = config["workflows"]["collect_votes"]

discovery = discover_campaigns(client, workflow_config)

print("\nDiscovered campaigns:", discovery["total_discovered"])

successful = 0
failed = 0

for index, campaign in enumerate(discovery["discovered"], start=1):

    print("\n" + "=" * 60)
    print(f"Campaign {index}/{discovery['total_discovered']}")
    print("Title:", campaign["title"])
    print("Card type:", campaign["card_type"])

    result = fetch_campaign_resources(
        client,
        campaign,
        workflow_config
    )

    details_ok = result["details"] is not None
    options_ok = result["options"] is not None

    if details_ok and options_ok and not result["errors"]:
        successful += 1
        status = "SUCCESS"
    else:
        failed += 1
        status = "FAILED"

    print("Details:", details_ok)
    print("Options:", options_ok)
    print("Status:", status)

    if result["details"]:
        print("Template:", result["details"].get("voteTemplate"))
        print("Vote type:", result["details"].get("voteType"))

    if result["options"]:
        groups = result["options"].get("groups", [])
        print("Option groups:", len(groups))
        print(
            "Total options:",
            sum(len(group.get("options", [])) for group in groups)
        )

    if result["errors"]:
        print("Errors:", result["errors"])


print("\n" + "=" * 60)
print("COLLECTION SUMMARY")
print("Discovered:", discovery["total_discovered"])
print("Successful:", successful)
print("Failed:", failed)
