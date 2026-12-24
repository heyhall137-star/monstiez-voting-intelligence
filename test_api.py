
import json
from pathlib import Path

from src.processors.json_parser import describe_structure


# Find the most recently saved Muniverse response.
files = sorted(
    Path("data/raw").glob("muniverse_ongoing_votes_*.json")
)

if not files:
    raise FileNotFoundError("No Muniverse response found.")

latest_file = files[-1]

with latest_file.open("r", encoding="utf-8") as file:
    response_data = json.load(file)

# Inspect the JSON structure.
structure = describe_structure(response_data)

print("File:", latest_file)
output_file = Path("data/samples/muniverse_structure.json")
output_file.parent.mkdir(parents=True, exist_ok=True)

with output_file.open("w", encoding="utf-8") as file:
    json.dump(structure, file, indent=2, ensure_ascii=False)

print("Structure saved to:", output_file)