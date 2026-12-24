
import json

from src.collectors.registry import load_platform_config
from src.collectors.http_client import APIClient


config = load_platform_config("muniverse")
client = APIClient(config)

vote_code = "09abcd34-dbdc-48b2-8d3d-b7a4d371610f"

print("Requesting campaign details...")

response = client.request(
    "vote_details",
    path_parameters={"vote_code": vote_code}
)

print("\nResponse type:", type(response).__name__)

if isinstance(response, dict):
    print("Top-level keys:", list(response.keys()))

    candidates = response.get("candidates")

    if isinstance(candidates, list):
        print("Candidate count:", len(candidates))

        if candidates:
            print("\nFirst candidate:")
            print(json.dumps(
                candidates[0],
                ensure_ascii=False,
                indent=2
            ))
    else:
        print("\nNo candidates list found at response['candidates'].")
        print(json.dumps(response, ensure_ascii=False, indent=2)[:3000])

else:
    print(json.dumps(response, ensure_ascii=False, indent=2)[:3000])

