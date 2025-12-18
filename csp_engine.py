"""Build and query the constraint model."""

from constraint import Problem

from seed_catalog import SEED_CATALOG, VARIABLES, Seed


def seed_matches_season(seed: Seed, season: str) -> bool:
    return "All" in seed.seasons or season in seed.seasons


def seed_matches_climate(seed: Seed, climate: str) -> bool:
    return "All" in seed.climates or climate in seed.climates


def harvest_window(days_to_harvest: int) -> str:
    if days_to_harvest <= 90:
        return "Short"
    if days_to_harvest <= 140:
        return "Medium"
    return "Long"


def build_problem(selections: dict[str, object]) -> Problem:
    problem = Problem()
    for var, domain in VARIABLES.items():
        problem.addVariable(var, domain)

    if "AvgTempC" in selections:
        problem.addVariable("AvgTempC", [int(selections["AvgTempC"])])
    if "RainfallMM" in selections:
        problem.addVariable("RainfallMM", [int(selections["RainfallMM"])])
    if "Budget" in selections:
        problem.addVariable("Budget", [int(selections["Budget"])])

    def climate_ok(seed_name: str, climate: str) -> bool:
        return seed_matches_climate(SEED_CATALOG[seed_name], climate)

    def crop_group_ok(seed_name: str, crop_group: str) -> bool:
        return SEED_CATALOG[seed_name].crop_group == crop_group

    def season_ok(seed_name: str, season: str) -> bool:
        return seed_matches_season(SEED_CATALOG[seed_name], season)

    def soil_ok(seed_name: str, soil: str) -> bool:
        return soil in SEED_CATALOG[seed_name].soils

    def harvest_window_ok(seed_name: str, window: str) -> bool:
        return harvest_window(SEED_CATALOG[seed_name].days_to_harvest) == window

    def water_need_ok(seed_name: str, water_need: str) -> bool:
        return SEED_CATALOG[seed_name].water_need == water_need

    def frost_risk_ok(seed_name: str, frost_risk: str) -> bool:
        return True if frost_risk == "Low" else SEED_CATALOG[seed_name].frost_tolerant

    def temp_ok(seed_name: str, avg_temp_c: int) -> bool:
        seed = SEED_CATALOG[seed_name]
        return seed.temp_min_c <= avg_temp_c <= seed.temp_max_c

    def rain_ok(seed_name: str, rainfall_mm: int) -> bool:
        seed = SEED_CATALOG[seed_name]
        return seed.rain_min_mm <= rainfall_mm <= seed.rain_max_mm

    def irrigation_available_ok(seed_name: str, irrigation_available: str) -> bool:
        seed = SEED_CATALOG[seed_name]
        return (not seed.needs_irrigation) if irrigation_available == "No" else True

    def irrigation_type_ok(seed_name: str, irrigation_type: str) -> bool:
        seed = SEED_CATALOG[seed_name]
        return irrigation_type in seed.irrigation_types

    def budget_ok(seed_name: str, budget: int) -> bool:
        return SEED_CATALOG[seed_name].price <= budget

    problem.addConstraint(season_ok, ("Seed", "Season"))
    problem.addConstraint(climate_ok, ("Seed", "Climate"))
    problem.addConstraint(crop_group_ok, ("Seed", "CropGroup"))
    problem.addConstraint(soil_ok, ("Seed", "Soil"))
    problem.addConstraint(harvest_window_ok, ("Seed", "HarvestWindow"))
    problem.addConstraint(water_need_ok, ("Seed", "WaterNeed"))
    problem.addConstraint(frost_risk_ok, ("Seed", "FrostRisk"))
    problem.addConstraint(irrigation_available_ok, ("Seed", "IrrigationAvailable"))
    problem.addConstraint(irrigation_type_ok, ("Seed", "IrrigationType"))

    if "AvgTempC" in selections:
        problem.addConstraint(temp_ok, ("Seed", "AvgTempC"))
    if "RainfallMM" in selections:
        problem.addConstraint(rain_ok, ("Seed", "RainfallMM"))
    if "Budget" in selections:
        problem.addConstraint(budget_ok, ("Seed", "Budget"))

    if "RainfallMM" in selections:
        problem.addConstraint(
            lambda irrigation_type, rainfall_mm: rainfall_mm >= 800 if irrigation_type == "Flood" else True,
            ("IrrigationType", "RainfallMM"),
        )

    problem.addConstraint(
        lambda irrigation_available, irrigation_type: irrigation_type == "N/A" if irrigation_available == "No" else irrigation_type != "N/A",
        ("IrrigationAvailable", "IrrigationType"),
    )

    for k, v in selections.items():
        if k == "Seed":
            continue
        if k in {
            "Season",
            "Climate",
            "CropGroup",
            "Soil",
            "HarvestWindow",
            "WaterNeed",
            "FrostRisk",
            "IrrigationAvailable",
            "IrrigationType",
        }:
            problem.addConstraint(lambda x, v=v: x == v, (k,))
        if k in {"AvgTempC", "RainfallMM", "Budget"}:
            problem.addConstraint(lambda x, v=int(v): int(x) == v, (k,))

    return problem


def feasible_solutions(selections: dict[str, object]) -> list[dict[str, object]]:
    return build_problem(selections).getSolutions()


def possible_values(var: str, selections: dict[str, object]) -> list[str]:
    sols = feasible_solutions(selections)
    return sorted({str(sol[var]) for sol in sols})


def feasible_seed_names(selections: dict[str, object]) -> list[str]:
    sols = feasible_solutions(selections)
    return sorted({str(sol["Seed"]) for sol in sols})


def temp_bounds_c(selections: dict[str, object]) -> tuple[int, int] | None:
    seeds = feasible_seed_names(selections)
    if not seeds:
        return None
    return (min(SEED_CATALOG[s].temp_min_c for s in seeds), max(SEED_CATALOG[s].temp_max_c for s in seeds))


def rain_bounds_mm(selections: dict[str, object]) -> tuple[int, int] | None:
    seeds = feasible_seed_names(selections)
    if not seeds:
        return None
    return (min(SEED_CATALOG[s].rain_min_mm for s in seeds), max(SEED_CATALOG[s].rain_max_mm for s in seeds))


def budget_bounds(selections: dict[str, object]) -> tuple[int, int] | None:
    seeds = feasible_seed_names(selections)
    if not seeds:
        return None
    prices = [SEED_CATALOG[s].price for s in seeds]
    return (min(prices), max(prices))
