
import time
import httpx


HEADERS = {
    "User-Agent": "MonstiezVotingIntelligence/0.1 (research project)",
    "Accept": "application/json"
}

MUSICBRAINZ_URL = "https://musicbrainz.org/ws/2/recording"


def search_musicbrainz(title, artist=None):
    query = f'recording:"{title}"'

    if artist:
        query += f' AND artist:"{artist}"'

    print(f"\n{'=' * 60}")
    print(f"Title: {title}")
    print(f"Artist filter: {artist}")
    print("=" * 60)

    for attempt in range(2):
        try:
            response = httpx.get(
                MUSICBRAINZ_URL,
                params={
                    "query": query,
                    "fmt": "json",
                    "limit": 10
                },
                headers=HEADERS,
                timeout=30
            )

            if response.status_code == 503:
                print("MusicBrainz temporarily unavailable (503).")

                if attempt == 0:
                    print("Retrying after 5 seconds...")
                    time.sleep(5)
                    continue

                print("Skipping this query.")
                return []

            response.raise_for_status()
            data = response.json()

            recordings = data.get("recordings", [])

            print("Total results:", data.get("count", 0))
            print("Returned results:", len(recordings))

            results = []

            for recording in recordings:
                artists = []

                for item in recording.get("artist-credit", []):
                    if isinstance(item, dict):
                        artists.append(item.get("name", ""))

                result = {
                    "title": recording.get("title"),
                    "artists": artists,
                    "id": recording.get("id"),
                    "score": recording.get("score")
                }

                results.append(result)
                print(result)

            return results

        except httpx.HTTPError as error:
            print("Request failed:", error)
            return []

    return []


def main():
    korean_results = search_musicbrainz(
        "체포하겠어",
        "ILLIT"
    )

    # Respect MusicBrainz rate limits.
    time.sleep(1.1)

    english_results = search_musicbrainz(
        "You're Under Arrest",
        "ILLIT"
    )

    korean_ids = {
        item["id"]
        for item in korean_results
        if item.get("id")
    }

    english_ids = {
        item["id"]
        for item in english_results
        if item.get("id")
    }

    common_ids = korean_ids.intersection(english_ids)

    print("\n" + "=" * 60)
    print("COMPARISON")
    print("=" * 60)

    print("Korean recording IDs:", korean_ids)
    print("English recording IDs:", english_ids)
    print("Shared recording IDs:", common_ids)

    if common_ids:
        print("\nPOTENTIAL SAME RECORDING: Shared ID found.")
    elif korean_ids and english_ids:
        print("\nNO SHARED ID: Further verification needed.")
    else:
        print("\nINCOMPLETE: One or both searches returned no results.")


if __name__ == "__main__":
    main()
