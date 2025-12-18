"""Small input helpers for the CLI."""


class RestartRequested(Exception):
    pass


_DESCRIPTIONS = {
    "Season": {"Summer": "hotter season", "Winter": "cooler season"},
    "Climate": {
        "Arid": "hot/dry; drought-prone",
        "Temperate": "moderate temperatures",
        "Subtropical": "warm with mild winters",
        "Tropical": "hot/humid",
        "Continental": "bigger seasonal swings",
    },
    "Soil": {
        "Loamy": "balanced soil; good drainage",
        "Clay": "holds water; heavier soil",
        "Sandy": "fast drainage; lighter soil",
        "Silty": "fine particles; retains moisture",
    },
    "CropGroup": {
        "Cereal/Grain": "staple grains",
        "Pulse/Legume": "protein-rich legumes",
        "Oilseed": "oil-bearing crops",
        "Fiber": "fiber crops",
        "Cash Crop": "higher value market crops",
        "Vegetable": "vegetable crops",
        "Spice": "spices and condiments",
    },
    "HarvestWindow": {"Short": "~<= 90 days", "Medium": "~91–140 days", "Long": "~> 140 days"},
    "WaterNeed": {"None": "minimal water", "Low": "low water", "Medium": "moderate water", "High": "high water"},
    "IrrigationType": {
        "N/A": "no irrigation needed/used",
        "Drip": "efficient, targeted watering",
        "Sprinkler": "sprays water like rainfall",
        "Furrow": "water flows in furrows",
        "Flood": "field flooding",
    },
    "IrrigationAvailable": {"Yes": "you can irrigate", "No": "rainfed only"},
    "FrostRisk": {"Low": "low chance of frost", "High": "risk of frost"},
}


def ask_restart() -> bool:
    while True:
        raw = input("Start over with new choices? (y/n): ").strip().casefold()
        if raw in {"y", "yes"}:
            return True
        if raw in {"n", "no"}:
            return False
        print("Please enter 'y' or 'n'.")


def prompt_int(
    label: str,
    *,
    min_value: int | None = None,
    max_value: int | None = None,
    allow_any: bool = False,
) -> int | None:
    while True:
        raw = input(label).strip()
        if raw.casefold() == "restart":
            raise RestartRequested()
        if allow_any and raw.casefold() == "any":
            return None
        try:
            value = int(raw)
        except ValueError:
            if allow_any:
                print("Please enter a whole number, 'any', or 'restart'.")
            else:
                print("Please enter a whole number or 'restart'.")
            continue

        if (min_value is not None and value < min_value) or (max_value is not None and value > max_value):
            if min_value is not None and max_value is not None:
                print(f"No options match that range. Valid range is {min_value}-{max_value} based on your choices so far.")
            else:
                print("No options match that value based on your choices so far.")
            continue
        return value


def describe_choice(var: str, value: str) -> str:
    return _DESCRIPTIONS.get(var, {}).get(value, "")


def prompt_choice_described(var: str, title: str, options: list[str], *, allow_any: bool) -> str | None:
    options_norm = [str(o) for o in options]
    while True:
        print(title)
        if allow_any:
            print("  0. Any")
        for i, opt in enumerate(options_norm, start=1):
            desc = describe_choice(var, opt)
            label = f"{opt} — {desc}" if desc else opt
            print(f"  {i}. {label}")

        raw = input("Select an option (number or text): ").strip()
        if raw.casefold() == "restart":
            raise RestartRequested()
        if allow_any and raw.casefold() == "any":
            return None

        if raw.isdigit():
            idx = int(raw)
            if allow_any and idx == 0:
                return None
            if 1 <= idx <= len(options_norm):
                return options_norm[idx - 1]

        for opt in options_norm:
            if raw.casefold() == opt.casefold():
                return opt

        if allow_any:
            print("Invalid selection. Try again (or type 'any' / 'restart').")
        else:
            print("Invalid selection. Try again (or type 'restart').")
