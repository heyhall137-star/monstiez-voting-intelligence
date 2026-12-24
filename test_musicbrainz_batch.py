from src.metadata.musicbrainz import (
    MusicBrainzClient,
    MusicBrainzUnavailable,
)
from pathlib import Path
import json
import httpx


PROJECT_ROOT = Path(__file__).resolve().parent

MUNIVERSE_FILE = (
    PROJECT_ROOT
    / "data/raw/muniverse/details/global_pre_voting_20261216_200329.json"
)

MUBEAT_FILE = (
    PROJECT_ROOT
    / "data/raw/mubeat/details/2111_20261216_200516.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data/processed/musicbrainz/batch_test.json"
)

BASE_URL = "https://musicbrainz.org/ws/2/recording"

HEADERS = {
    "User-Agent": "MonstiezVotingIntelligence/0.1 (research project)",
    "Accept": "application/json"
}

# These are test samples, not permanent matching rules.
SAMPLE_IDS = {
    "muniverse": [34610, 34619, 34618, 34621, 34612],
    "mubeat": [62758, 62748, 62749, 62725, 62757]
}


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def extract_muniverse_candidates(data):
    return data.get("candidates", [])


def extract_mubeat_candidates(data):
    return data.get("vote_candidate_list", [])


def prepare_candidates():
    muniverse_data = load_json(MUNIVERSE_FILE)
    mubeat_data = load_json(MUBEAT_FILE)

    candidates = []

    for item in extract_muniverse_candidates(muniverse_data):
        if item.get("candidateSeq") not in SAMPLE_IDS["muniverse"]:
            continue

        candidates.append({
            "platform": "muniverse",
            "candidate_id": item.get("candidateSeq"),
            "artist": item.get("name"),
            "title": item.get("nameEn")
        })

    for item in extract_mubeat_candidates(mubeat_data):
        if item.get("vote_candidate_id") not in SAMPLE_IDS["mubeat"]:
            continue

        song = item.get("song_info") or {}

        candidates.append({
            "platform": "mubeat",
            "candidate_id": item.get("vote_candidate_id"),
            "artist": song.get("artistname"),
            "title": song.get("title")
        })

    return candidates



def search_musicbrainz(client, candidate):
    title = candidate.get("title")

    result = {
        **candidate,
        "search_status": "not_searched",
        "musicbrainz_results": []
    }

    if not title:
        result["search_status"] = "missing_title"
        return result

    print(
        f"\nSearching: {candidate['platform']} | "
        f"{candidate['artist']} | {title}"
    )

    try:
        data = client.search_recordings(
            f'recording:"{title}"',
            limit=5
        )

        for recording in data.get("recordings", []):
            artists = []

            for credit in recording.get("artist-credit", []):
                if isinstance(credit, dict):
                    artists.append(credit.get("name", ""))

            result["musicbrainz_results"].append({
                "title": recording.get("title"),
                "artists": artists,
                "recording_id": recording.get("id"),
                "score": recording.get("score")
            })

        result["search_status"] = "success"

        print(
            "Results:",
            len(result["musicbrainz_results"])
        )

        for match in result["musicbrainz_results"]:
            print(match)

    except MusicBrainzUnavailable as error:
        result["search_status"] = "service_unavailable"
        result["error"] = str(error)
        print("MusicBrainz unavailable:", error)

    except Exception as error:
        result["search_status"] = "request_error"
        result["error"] = str(error)
        print("Request failed:", error)

    return result



def main():
    candidates = prepare_candidates()

    print("Candidates selected:", len(candidates))

    results = []

    with MusicBrainzClient() as client:
        for candidate in candidates:
            results.append(
                search_musicbrainz(client, candidate)
            )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            results,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\n" + "=" * 60)
    print("BATCH SUMMARY")
    print("=" * 60)

    for status in sorted({
        item["search_status"] for item in results
    }):
        count = sum(
            item["search_status"] == status
            for item in results
        )
        print(f"{status}: {count}")

    print("\nSaved:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
