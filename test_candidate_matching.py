
import json
import re
import unicodedata
from pathlib import Path


def normalize(value):
    if not value:
        return ""

    value = unicodedata.normalize("NFKC", str(value))
    value = value.casefold()
    return re.sub(r"[^\w]", "", value)


def extract_muniverse(candidate):
    return {
        "source_id": candidate.get("candidateSeq"),
        "artist": candidate.get("name", ""),
        "title": candidate.get("nameEn", ""),
    }


def extract_mubeat(candidate):
    song = candidate.get("song_info") or {}

    return {
        "source_id": candidate.get("vote_candidate_id"),
        "song_id": song.get("songid"),
        "artist": song.get("artistname", ""),
        "title": song.get("title", ""),
    }


muniverse_data = json.loads(
    Path(
        "data/raw/muniverse/details/"
        "global_pre_voting_20261216_200329.json"
    ).read_text(encoding="utf-8")
)

mubeat_data = json.loads(
    Path(
        "data/raw/mubeat/details/"
        "2111_20261216_200516.json"
    ).read_text(encoding="utf-8")
)

muniverse_candidates = [
    extract_muniverse(item)
    for item in muniverse_data.get("candidates", [])
]

mubeat_candidates = [
    extract_mubeat(item)
    for item in mubeat_data.get("vote_candidate_list", [])
]


results = []

for left in muniverse_candidates:
    for right in mubeat_candidates:
        artist_exact = (
            normalize(left["artist"])
            == normalize(right["artist"])
            and bool(normalize(left["artist"]))
        )

        title_exact = (
            normalize(left["title"])
            == normalize(right["title"])
            and bool(normalize(left["title"]))
        )

        if artist_exact and title_exact:
            classification = "exact_artist_and_title"
        elif artist_exact:
            classification = "exact_artist_only"
        elif title_exact:
            classification = "exact_title_only"
        else:
            classification = "no_exact_match"

        results.append({
            "muniverse": left,
            "mubeat": right,
            "artist_exact": artist_exact,
            "title_exact": title_exact,
            "classification": classification,
        })


matched_results = [
    item for item in results
    if item["classification"] != "no_exact_match"
]

summary = {}

for item in matched_results:
    classification = item["classification"]
    summary[classification] = summary.get(classification, 0) + 1


print("=" * 70)
print("CANDIDATE PAIR MATCHING")
print("=" * 70)

print("Muniverse candidates:", len(muniverse_candidates))
print("Mubeat candidates:", len(mubeat_candidates))
print("Total possible pairs:", len(results))
print("Pairs with at least one exact match:", len(matched_results))

print("\nCLASSIFICATION SUMMARY")

for classification, count in sorted(summary.items()):
    print(f"{classification}: {count}")


print("\nEXACT ARTIST + TITLE MATCHES")
print("=" * 70)

for item in matched_results:
    if item["classification"] == "exact_artist_and_title":
        print({
            "muniverse_id": item["muniverse"]["source_id"],
            "mubeat_id": item["mubeat"]["source_id"],
            "artist": item["muniverse"]["artist"],
            "title": item["muniverse"]["title"],
        })


output_path = Path(
    "data/processed/candidate_matching/"
    "candidate_pair_evidence.json"
)

output_path.parent.mkdir(parents=True, exist_ok=True)

output_path.write_text(
    json.dumps(matched_results, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print("\nSaved evidence report:", output_path)
