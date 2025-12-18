"""Interactive seed recommendation using constraints."""


import csp_engine as csp
import scoring
from ui import RestartRequested, ask_restart, prompt_choice_described, prompt_int


def recommend() -> None:
    print("\nFarmer Helper Seed Recommendation System\n")
    print("Type 'any' to skip a question, or 'restart' to start over.\n")

    while True:
        selections: dict[str, object] = {}
        try:
            def no_options(msg: str = "No options remain after your selections.") -> None:
                print(msg)
                if ask_restart():
                    raise RestartRequested()
                raise SystemExit

            def ask_choice(var: str, title: str, *, key: str | None = None) -> str | None:
                options = csp.possible_values(var, selections)
                if not options:
                    no_options()
                choice = prompt_choice_described(var, title, options, allow_any=True)
                if choice is not None:
                    selections[key or var] = choice
                return choice

            def ask_number(
                var: str,
                *,
                bounds: tuple[int, int] | None,
                label: str,
                min_value: int,
                max_value: int | None = None,
                no_match_msg: str,
            ) -> None:
                if bounds is None:
                    no_options()
                while True:
                    value = prompt_int(label, min_value=min_value, max_value=max_value, allow_any=True)
                    if value is None:
                        return
                    trial = dict(selections)
                    trial[var] = value
                    if csp.feasible_solutions(trial):
                        selections[var] = value
                        return
                    print(no_match_msg)

            # 1) Season
            ask_choice("Season", "Season:")

            # 2) Climate
            ask_choice("Climate", "Climate:")

            # 3) Crop group
            ask_choice("CropGroup", "Crop type:")

            # 4) Soil type
            ask_choice("Soil", "Soil type:")

            # 5) Harvest window
            ask_choice("HarvestWindow", "How soon do you want to harvest?")

            # 6) Water need
            ask_choice("WaterNeed", "Preferred water requirement:")

            # 7) Frost risk
            ask_choice("FrostRisk", "Frost risk in your area:")

            # 8) Temperature
            temp_bounds = csp.temp_bounds_c(selections)
            if temp_bounds is None:
                no_options()
            tmin, tmax = temp_bounds
            ask_number(
                "AvgTempC",
                bounds=temp_bounds,
                label=f"Average temperature (°C) [{tmin}-{tmax}] (or 'any'): ",
                min_value=tmin,
                max_value=tmax,
                no_match_msg="No options for that temperature range based on your choices so far.",
            )

            # 9) Rainfall
            rain_bounds = csp.rain_bounds_mm(selections)
            if rain_bounds is None:
                no_options()
            rmin, rmax = rain_bounds
            ask_number(
                "RainfallMM",
                bounds=rain_bounds,
                label=f"Rainfall (mm) [{rmin}-{rmax}] (or 'any'): ",
                min_value=rmin,
                max_value=rmax,
                no_match_msg="No options for that rainfall range based on your choices so far.",
            )

            # 10) Irrigation availability
            irrigation_available = ask_choice("IrrigationAvailable", "Do you have irrigation available?")

            # 11) Irrigation type
            if irrigation_available == "No":
                selections["IrrigationType"] = "N/A"
            elif irrigation_available is not None:
                ask_choice("IrrigationType", "Irrigation type:")

            # 12) Budget
            budget_bounds = csp.budget_bounds(selections)
            if budget_bounds is None:
                no_options()
            bmin, bmax = budget_bounds
            ask_number(
                "Budget",
                bounds=budget_bounds,
                label=f"Budget (same unit as prices) [min {bmin}, max seed price {bmax}] (or 'any'): ",
                min_value=bmin,
                no_match_msg="No options for that budget based on your choices so far.",
            )

        except SystemExit:
            return
        except RestartRequested:
            continue

        final_solutions = csp.feasible_solutions(selections)
        feasible_seed_names = sorted({str(sol["Seed"]) for sol in final_solutions})
        if not feasible_seed_names:
            print("\nNo seeds satisfy these constraints.")
            if ask_restart():
                continue
            return

        # Ranking preference
        try:
            priority = prompt_choice_described(
                "Ranking",
                "What matters most for ranking?",
                ["Balanced", "Lowest Cost", "Fastest Harvest", "Lowest Water", "Highest Yield"],
                allow_any=False,
            )
        except RestartRequested:
            continue
        assert priority is not None

        ranked, ranks, eval_scores_by_seed, weights = scoring.score_and_rank(feasible_seed_names, priority)

        try:
            k = prompt_int(
                f"Show top K results? Enter 1-{len(ranked)} (or 'any' for all): ",
                min_value=1,
                max_value=len(ranked),
                allow_any=True,
            )
        except RestartRequested:
            continue

        show = ranked if k is None else ranked[: int(k)]
        why = scoring.build_why_labels(show, eval_scores_by_seed, weights)

        print("\n==================== RECOMMENDED SEEDS ====================")
        print(f"Found {len(feasible_seed_names)} matching seed(s). Showing {len(show)}.")
        print(f"Ranking focus: {priority}")
        print("\nTop picks:")
        scoring.print_ranked_table(seeds=show, ranks=ranks, why=why)
        print("\n==========================================================")
        return


if __name__ == "__main__":
    try:
        recommend()
    except KeyboardInterrupt:
        print("\nCancelled.")
