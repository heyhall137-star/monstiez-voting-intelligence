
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


muniverse = json.loads(
    Path(
        "data/raw/muniverse/details/"
        "global_pre_voting_20261216_200329.json"
    ).read_text(encoding="utf-8")
)

mubeat = json.loads(
    Path(
        "data/raw/mubeat/details/"
        "2111_20261216_200516.json"
    ).read_text(encoding="utf-8")
)

m_candidates = muniverse["candidates"]
b_candidates = mubeat["vote_candidate_list"]


def get_mubeat_artist(candidate):
    return candidate.get("song_info", {}).get("artistname", "")


def get_mubeat_title(candidate):
    return candidate.get("song_info", {}).get("title", "")


unresolved_muniverse = []
unmatched_mubeat = []

for candidate in m_candidates:
    artist = normalize(candidate.get("name"))
    title = normalize(candidate.get("nameEn"))

    title_matches = [
        other for other in b_candidates
        if title and title == normalize(get_mubeat_title(other))
    ]

    artist_matches = [
        other for other in b_candidates
        if artist and artist == normalize(get_mubeat_artist(other))
    ]

    if not title_matches and not artist_matches:
        unresolved_muniverse.append(candidate)


for candidate in b_candidates:
    artist = normalize(get_mubeat_artist(candidate))
    title = normalize(get_mubeat_title(candidate))

    title_matches = [
        other for other in m_candidates
        if title and title == normalize(other.get("nameEn"))
    ]

    artist_matches = [
        other for other in m_candidates
        if artist and artist == normalize(other.get("name"))
    ]

    if not title_matches and not artist_matches:
        unmatched_mubeat.append(candidate)


print("=" * 60)
print("UNRESOLVED MUNIVERSE CANDIDATES")
print("=" * 60)

for candidate in unresolved_muniverse:
    print({
        "id": candidate.get("candidateSeq"),
        "artist": candidate.get("name"),
        "title": candidate.get("nameEn")
    })


print("\n" + "=" * 60)
print("UNMATCHED MUBEAT CANDIDATES")
print("=" * 60)

for candidate in unmatched_mubeat:
    song = candidate.get("song_info", {})

    print({
        "candidate_id": candidate.get("vote_candidate_id"),
        "song_id": song.get("songid"),
        "artist": song.get("artistname"),
        "title": song.get("title")
    })


print("\nSUMMARY")
print("Unresolved Muniverse:", len(unresolved_muniverse))
print("Unmatched Mubeat:", len(unmatched_mubeat))
