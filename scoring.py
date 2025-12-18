"""Ranking and small output helpers."""

from seed_catalog import SEED_CATALOG, WaterNeed


def compute_ranks(supports: list[tuple[str, float]]) -> dict[str, int]:
    sorted_items = sorted(supports, key=lambda x: -x[1])
    ranks: dict[str, int] = {}
    prev_support: float | None = None
    items_seen = 0
    higher_count = 0
    for item, sup in sorted_items:
        if sup != prev_support:
            higher_count = items_seen
            prev_support = sup
        ranks[item] = 1 + higher_count
        items_seen += 1
    return ranks


def compute_utility(eval_scores: dict[str, float], weights: dict[str, float]) -> float:
    return sum(eval_scores[k] * weights[k] for k in eval_scores)


def normalize(values: list[float], *, higher_is_better: bool) -> list[float]:
    if not values:
        return []
    vmin = min(values)
    vmax = max(values)
    if vmax == vmin:
        return [1.0 for _ in values]
    if higher_is_better:
        return [(v - vmin) / (vmax - vmin) for v in values]
    return [(vmax - v) / (vmax - vmin) for v in values]


def water_need_to_number(water_need: WaterNeed) -> int:
    return {"None": 0, "Low": 1, "Medium": 2, "High": 3}[water_need]


def priority_weights(priority: str) -> dict[str, float]:
    presets: dict[str, dict[str, float]] = {
        "Balanced": {"price": 0.25, "harvest": 0.25, "water": 0.25, "yield": 0.25},
        "Lowest Cost": {"price": 0.50, "harvest": 0.15, "water": 0.15, "yield": 0.20},
        "Fastest Harvest": {"price": 0.15, "harvest": 0.50, "water": 0.15, "yield": 0.20},
        "Lowest Water": {"price": 0.15, "harvest": 0.15, "water": 0.50, "yield": 0.20},
        "Highest Yield": {"price": 0.15, "harvest": 0.15, "water": 0.15, "yield": 0.55},
    }
    return presets[priority]


def highlight_reason(top_criteria: list[str]) -> str:
    label = {
        "price": "Affordable",
        "harvest": "Fast harvest",
        "water": "Low water",
        "yield": "High yield",
    }
    picked = [label[c] for c in top_criteria if c in label]
    return "; ".join(picked[:2]) if picked else "Good overall fit"


def build_why_labels(
    seeds: list[str],
    eval_scores_by_seed: dict[str, dict[str, float]],
    weights: dict[str, float],
) -> dict[str, str]:
    why: dict[str, str] = {}
    for seed_name in seeds:
        scores = eval_scores_by_seed[seed_name]
        contributions = {k: scores[k] * weights[k] for k in scores}
        top = [k for k, _ in sorted(contributions.items(), key=lambda kv: (-kv[1], kv[0]))[:2]]
        why[seed_name] = highlight_reason(top)
    return why


def print_ranked_table(*, seeds: list[str], ranks: dict[str, int], why: dict[str, str]) -> None:
    if not seeds:
        return

    headers = ["Rank", "Seed", "Why", "Price", "Days", "Water"]
    rows: list[list[str]] = []
    for seed_name in seeds:
        seed = SEED_CATALOG[seed_name]
        rows.append(
            [
                f"#{ranks[seed_name]}",
                seed.name,
                why.get(seed_name, ""),
                str(seed.price),
                str(seed.days_to_harvest),
                str(seed.water_need),
            ]
        )

    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def fmt(cols: list[str]) -> str:
        return "  ".join(c.ljust(widths[i]) for i, c in enumerate(cols))

    print(fmt(headers))
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print(fmt(row))


def score_and_rank(seed_names: list[str], priority: str) -> tuple[list[str], dict[str, int], dict[str, dict[str, float]], dict[str, float]]:
    weights = priority_weights(priority)

    price_vals = [float(SEED_CATALOG[s].price) for s in seed_names]
    harvest_vals = [float(SEED_CATALOG[s].days_to_harvest) for s in seed_names]
    water_vals = [float(water_need_to_number(SEED_CATALOG[s].water_need)) for s in seed_names]
    yield_vals = [float(SEED_CATALOG[s].yield_index) for s in seed_names]

    price_scores = normalize(price_vals, higher_is_better=False)
    harvest_scores = normalize(harvest_vals, higher_is_better=False)
    water_scores = normalize(water_vals, higher_is_better=False)
    yield_scores = normalize(yield_vals, higher_is_better=True)

    utilities: dict[str, float] = {}
    eval_scores_by_seed: dict[str, dict[str, float]] = {}

    for i, seed_name in enumerate(seed_names):
        scores = {
            "price": price_scores[i],
            "harvest": harvest_scores[i],
            "water": water_scores[i],
            "yield": yield_scores[i],
        }
        eval_scores_by_seed[seed_name] = scores
        utilities[seed_name] = compute_utility(scores, weights)

    supports = [(name, round(utilities[name], 6)) for name in seed_names]
    ranks = compute_ranks(supports)
    ranked = sorted(seed_names, key=lambda s: (-utilities[s], s))

    return ranked, ranks, eval_scores_by_seed, weights
