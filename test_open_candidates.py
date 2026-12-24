
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from src.collectors.registry import load_platform_config
from src.collectors.http_client import APIClient


# Load the latest campaign collection.
files = sorted(
    Path("data/processed/muniverse").glob("campaigns_*.json")
)

if not files:
    raise FileNotFoundError("No campaign collection found.")

with files[-1].open("r", encoding="utf-8") as file:
    campaigns = json.load(file)

open_campaigns = [
    campaign
    for campaign in campaigns
    if campaign.get("status") == "OPEN"
]

config = load_platform_config("muniverse")
client = APIClient(config)

details_by_vote_code = {}
errors = []

print(f"Inspecting {len(open_campaigns)} open campaigns...\n")

for index, campaign in enumerate(open_campaigns, start=1):
    vote_code = campaign["voteCode"]
    vote_name = campaign.get("voteName", "Unknown")

    print(f"[{index}/{len(open_campaigns)}] {vote_name}")

    try:
        response = client.request(
            "vote_details",
            path_parameters={"vote_code": vote_code}
        )

        # Preserve the complete original API response.
        details_by_vote_code[vote_code] = response

        candidates = response.get("candidates", [])

        print(f"  Candidates: {len(candidates)}")

        for candidate in candidates:
            name = candidate.get("nameEn") or candidate.get("name")
            print(f"  - {name}")

    except Exception as error:
        errors.append({
            "voteCode": vote_code,
            "voteName": vote_name,
            "error": str(error)
        })
        print(f"  ERROR: {error}")

    time.sleep(0.15)

# Save the original detail responses.
timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

output_dir = Path("data/raw/muniverse")
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / f"open_campaign_details_{timestamp}.json"

with output_file.open("w", encoding="utf-8") as file:
    json.dump(
        details_by_vote_code,
        file,
        ensure_ascii=False,
        indent=2
    )

print("\nCollection completed!")
print("Campaigns requested:", len(open_campaigns))
print("Successful responses:", len(details_by_vote_code))
print("Failed responses:", len(errors))
print("Saved raw responses:", output_file)

if errors:
    print("\nErrors:")
    for error in errors:
        print(error)
