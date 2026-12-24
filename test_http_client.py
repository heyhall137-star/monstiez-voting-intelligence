
from src.collectors.registry import load_platform_config
from src.collectors.http_client import APIClient


config = load_platform_config("muniverse")
client = APIClient(config)

print("Requesting Muniverse page 1...")

response = client.request(
    "all_votes",
    query_parameters={"page": 1}
)

print("\nRequest successful!")
print("Response type:", type(response).__name__)

if isinstance(response, dict):
    print("Top-level keys:", list(response.keys()))
    print("Current page:", response.get("currentPage"))
    print("Last page:", response.get("lastPage"))
    print("Total campaigns:", response.get("total"))
    print("Campaigns returned:", len(response.get("data", [])))
