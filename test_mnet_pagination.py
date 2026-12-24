
from src.collectors.registry import load_platform_config
from src.collectors.http_client import APIClient
from src.collectors.pagination import collect_paginated


config = load_platform_config("mnet")
client = APIClient(config)

result = collect_paginated(client, "vote_tab")

print("\nCollection completed!")
print("Cards collected:", len(result["records"]))
print("Pages collected:", result["pages_collected"])
print("Raw pages preserved:", len(result["raw_pages"]))
print("Has more pages:", result["raw_pages"][-1]["hasNext"])

print("\nCard types:")
for card in result["records"]:
    print("-", card.get("type"), "|", card.get("title", "(no title)"))
