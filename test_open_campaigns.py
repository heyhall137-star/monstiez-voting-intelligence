
import json
from pathlib import Path

files = sorted(
    Path("data/processed/muniverse").glob("campaigns_*.json")
)

if not files:
    raise FileNotFoundError("No collected campaign JSON found.")

latest_file = files[-1]

with latest_file.open("r", encoding="utf-8") as file:
    campaigns = json.load(file)

open_campaigns = [
    campaign
    for campaign in campaigns
    if campaign.get("status") == "OPEN"
]

print(f"Source file: {latest_file}")
print(f"Total campaigns: {len(campaigns)}")
print(f"Open campaigns: {len(open_campaigns)}")
print()

for index, campaign in enumerate(open_campaigns, start=1):
    event = campaign.get("event") or {}

    print(f"{index}. {campaign.get('voteName')}")
    print(f"   Vote code: {campaign.get('voteCode')}")
    print(f"   Event: {event.get('name')}")
    print(f"   Event code: {event.get('eventCode')}")
    print(f"   Type: {campaign.get('voteType')}")
    print(f"   Start: {campaign.get('startTime')}")
    print(f"   End: {campaign.get('endTime')}")
    print()
