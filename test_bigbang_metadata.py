
import time
import httpx


BASE_URL = "https://musicbrainz.org/ws/2/recording"

HEADERS = {
    "User-Agent": "MonstiezVotingIntelligence/0.1 (research project)",
    "Accept": "application/json"
}


def search_recording(title, artist):
    query = f'recording:"{title}" AND artist:"{artist}"'

    print(f"\n{'=' * 60}")
    print(f"SEARCH: {title} | {artist}")
    print("=" * 60)

    for attempt in range(2):
        try:
            response = httpx.get(
                BASE_URL,
                params={
                    "query": query,
                    "fmt": "json",
                    "limit": 10
                },
                headers=HEADERS,
                timeout=30
            )

            if response.status_code == 503:
                print("MusicBrainz temporarily unavailable.")

                if attempt == 0:
                    time.sleep(5)
                    continue

                return []

            response.raise_for_status()
            results = response.json().get("recordings", [])

            print("Results:", len(results))

            for item in results:
                artists = [
                    credit.get("name", "")
                    for credit in item.get("artist-credit", [])
                    if isinstance(credit, dict)
                ]

                print({
                    "title": item.get("title"),
                    "artists": artists,
                    "id": item.get("id"),
                    "score": item.get("score")
                })

            return results

        except httpx.HTTPError as error:
            print("Request failed:", error)
            return []

    return []


def inspect_recording(recording_id):
    response = httpx.get(
        f"{BASE_URL}/{recording_id}",
        params={
            "fmt": "json",
            "inc": "artist-credits+releases+aliases"
        },
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()
    data = response.json()

    artists = [
        item.get("artist", {}).get("name")
        for item in data.get("artist-credit", [])
        if isinstance(item, dict)
    ]

    print({
        "id": recording_id,
        "title": data.get("title"),
        "artists": artists,
        "aliases": [
            item.get("name")
            for item in data.get("aliases", [])
        ],
        "releases": [
            item.get("title")
            for item in data.get("releases", [])
        ]
    })


def main():
    korean = search_recording(
        "삐그덕",
        None
    )

    time.sleep(1.1)

    english = search_recording(
        "seesaw",
        "Crush"
    )

    ids = list(dict.fromkeys(
        item["id"]
        for item in korean + english
        if item.get("id")
    ))

    print("\n" + "=" * 60)
    print("RECORDING DETAILS")
    print("=" * 60)

    for recording_id in ids:
        try:
            inspect_recording(recording_id)
        except httpx.HTTPError as error:
            print("Inspection failed:", error)

        time.sleep(1.1)


if __name__ == "__main__":
    main()
