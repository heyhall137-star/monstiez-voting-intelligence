from src.storage.json_store import save_json
from datetime import datetime, timezone
from src.collectors.registry import load_platform_config
from src.collectors.http_client import APIClient
from src.collectors.pagination import collect_paginated


# Load Higher Fan configuration.
config = load_platform_config("higher_fan")
client = APIClient(config)

# Collect the event list.
result = collect_paginated(client, "list_events")

events = result["records"]

if not events:
    raise RuntimeError("No Higher Fan events were found.")

# Select the first event and retrieve its ID.
event = events[0]
event_id = event["_id"]

print("Selected event:", event.get("titleEn") or event.get("title"))
print("Event ID:", event_id)

# Request the event details.
details_response = client.request(
    "event_details",
    json_body={
        "eventId": event_id,
        "previousClear": True
    }
)

if details_response.get("status") != "Success":
    raise RuntimeError("Higher Fan details request was unsuccessful.")

details = details_response["data"]
# Preserve the complete original API response.
timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

output_path = (
    f"data/raw/higher_fan/event_details_{timestamp}.json"
)

saved_path = save_json(
    details_response,
    output_path
)

print("Raw details saved:", saved_path)

print("\nDetails retrieved successfully!")
print("Detail fields:", list(details.keys()))
print("Candidate count:", len(details.get("votingEntities", [])))
print("Total votes:", details.get("totalVoteCount"))
print("Description available:", bool(details.get("informationEn")))
