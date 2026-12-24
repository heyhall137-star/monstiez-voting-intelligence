
import json
from pathlib import Path

manifest_dir = Path("data/raw/mnet/manifests")
manifests = sorted(manifest_dir.glob("collection_*.json"))

with manifests[-1].open(encoding="utf-8") as file:
    manifest = json.load(file)

for campaign in manifest["campaigns"]:

    with open(campaign["details_file"], encoding="utf-8") as file:
        details = json.load(file)

    print("\n" + "=" * 60)
    print("CAMPAIGN:", campaign["title"])

    print("\nGUIDE-RELATED FIELDS:")

    for key, value in details.items():
        if any(word in key.lower() for word in (
            "guide", "rule", "instruction", "notice", "url", "link"
        )):
            print(f"{key}: {value!r}")

    print("\nENTRY IMAGE URLS:")
    print(details.get("entryImageUrls"))
