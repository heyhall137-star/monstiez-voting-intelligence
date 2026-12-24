
import json

from src.processors.json_parser import describe_structure


file_path = "data/samples/mnet.json"

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)


print("Top-level keys:", list(data.keys()))

campaigns = data.get("content", [])

print("Number of campaigns:", len(campaigns))
print("Has next page:", data.get("hasNext"))


print("\n--- CAMPAIGN STRUCTURES ---")

for index, campaign in enumerate(campaigns, start=1):
    print(f"\nCampaign {index}")
    print("Title:", campaign.get("title"))
    print("Type:", campaign.get("type"))
    print("Vote type:", campaign.get("voteType"))
    print("Campaign fields:", list(campaign.keys()))

    items = campaign.get("items", [])

    print("Number of candidates:", len(items))

    if items:
        print("Candidate fields:", list(items[0].keys()))


print("\n--- COMPLETE JSON STRUCTURE ---")

structure = describe_structure(data)

print("Root type:", structure["type"])
print("Root fields:", list(structure["fields"].keys()))
