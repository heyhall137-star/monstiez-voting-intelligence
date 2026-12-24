
from src.collectors.registry import load_platform_config
from src.collectors.http_client import APIClient
from src.collectors.pagination import collect_paginated, get_value


config = load_platform_config("mnet")
client = APIClient(config)

# Collect all available vote-tab pages.
result = collect_paginated(client, "vote_tab")

cards = result["records"]

print(f"\nTotal cards: {len(cards)}")

# Inspect each distinct card type.
card_types = {}

for card in cards:
    card_type = card.get("type", "UNKNOWN")

    card_types.setdefault(card_type, []).append(card)


for card_type, items in card_types.items():
    print("\n" + "=" * 60)
    print(f"CARD TYPE: {card_type}")
    print(f"COUNT: {len(items)}")

    # Inspect every card's top-level fields.
    for index, card in enumerate(items, start=1):
        print(f"\nCard {index}")
        print("Title:", card.get("title"))
        print("Fields:", list(card.keys()))

        # Show identifier-related fields without assuming they exist.
        print("ID:", card.get("id"))
        print("Link:", card.get("link"))
        print("Vote type:", card.get("voteType"))
        print("Button:", card.get("button"))
        print("Subtitle:", card.get("subtitle"))
        print("Geo block:", card.get("geoBlock"))
        print("Membership:", card.get("membership"))
        print("Tracking ID:", card.get("trackingId"))
        # Inspect candidate/item structure when available.
        card_items = card.get("items")

        if isinstance(card_items, list):
            print("Items count:", len(card_items))

            if card_items:
                print("First item fields:", list(card_items[0].keys()))
        else:
            print("Items:", type(card_items).__name__)
