
import httpx
import json

RECORDING_IDS = [
    "128021a4-4ab2-492b-9f3c-0ebcf2b3e457",
    "1ac98d8f-9cfd-44c2-b68f-ac0780474218"
]

HEADERS = {
    "User-Agent": "MonstiezVotingIntelligence/0.1 (research project)",
    "Accept": "application/json"
}


def inspect_recording(recording_id):
    url = (
        f"https://musicbrainz.org/ws/2/recording/"
        f"{recording_id}"
    )

    response = httpx.get(
        url,
        params={
            "fmt": "json",
            "inc": "artist-credits+releases+aliases"
        },
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()
    data = response.json()

    print("\n" + "=" * 60)
    print("RECORDING:", recording_id)
    print("=" * 60)

    print(json.dumps({
        "title": data.get("title"),
        "artist_credit": data.get("artist-credit"),
        "aliases": data.get("aliases"),
        "releases": [
            {
                "title": release.get("title"),
                "date": release.get("date"),
                "id": release.get("id")
            }
            for release in data.get("releases", [])
        ]
    }, ensure_ascii=False, indent=2))


for recording_id in RECORDING_IDS:
    try:
        inspect_recording(recording_id)
    except httpx.HTTPError as error:
        print(f"\nFailed to inspect {recording_id}: {error}")
