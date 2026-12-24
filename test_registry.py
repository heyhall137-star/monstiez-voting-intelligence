
from src.collectors.registry import (
    list_platforms,
    load_platform_config
)


print("Available platforms:")
print(list_platforms())

print("\nLoading Muniverse configuration...")

config = load_platform_config("muniverse")

print("Platform:", config["platform"]["name"])
print("Authentication:", config["authentication"]["type"])
print("Available endpoints:", list(config["endpoints"].keys()))

print("\nRegistry test completed!")
