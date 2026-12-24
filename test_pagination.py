from datetime import datetime, timezone

from src.storage.json_store import save_json

from src.collectors.registry import load_platform_config
from src.collectors.http_client import APIClient
from src.collectors.pagination import collect_paginated


config = load_platform_config("muniverse")
client = APIClient(config)

print("Starting paginated collection...")

result = collect_paginated(
    client,
    "all_votes"
)

campaigns = result["records"]
raw_pages = result["raw_pages"]

import json
from datetime import datetime, timezone
from pathlib import Path

timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

output_dir = Path("data/processed/muniverse")
output_dir.mkdir(parents=True, exist_ok=True)

# output_file = output_dir / f"campaigns_{timestamp}.json"

# with output_file.open("w", encoding="utf-8") as file:
#     json.dump(
#         campaigns,
#         file,
#         ensure_ascii=False,
#         indent=2
#     )

# print("\nSaved combined campaigns to:", output_file)

print("\nCollection completed!")
timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

platform_id = config["platform"]["id"]
endpoint_name = "all_votes"

# Save combined records.
records_path = (
    Path("data/processed")
    / platform_id
    / f"{endpoint_name}_records_{timestamp}.json"
)

save_json(campaigns, records_path)

# Save original API responses, including pagination metadata.
raw_path = (
    Path("data/raw")
    / platform_id
    / f"{endpoint_name}_pages_{timestamp}.json"
)

save_json(raw_pages, raw_path)

print("\nSaved combined records:", records_path)
print("Saved original API pages:", raw_path)

print("Total campaigns collected:", len(campaigns))

if campaigns:
    print("\nFirst campaign:")
    print("Name:", campaigns[0].get("voteName"))
    print("Code:", campaigns[0].get("voteCode"))

    print("\nLast campaign:")
    print("Name:", campaigns[-1].get("voteName"))
    print("Code:", campaigns[-1].get("voteCode"))

print("Pages collected:", result["pages_collected"])
print("API last page:", result["last_page"])
print("Raw page responses preserved:", len(raw_pages))