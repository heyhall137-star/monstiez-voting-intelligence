
import json
from pathlib import Path

files = {
    "Muniverse": Path(
        "data/raw/muniverse/details/"
        "global_pre_voting_20261216_200329.json"
    ),
    "Mubeat": Path(
        "data/raw/mubeat/details/"
        "2111_20261216_200516.json"
    )
}

for platform, path in files.items():
    data = json.loads(path.read_text(encoding="utf-8"))

    candidates = (
        data.get("candidates", [])
        if platform == "Muniverse"
        else data.get("vote_candidate_list", [])
    )

    print(f"\n{'=' * 60}")
    print(platform)
    print("Candidate count:", len(candidates))

    for candidate in candidates[:3]:
        print("\nCandidate fields:", list(candidate.keys()))
        print(json.dumps(
            candidate,
            ensure_ascii=False,
            indent=2
        ))
