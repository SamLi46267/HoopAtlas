"""Export synthetic prospect forecasts for the browser-only approximation."""
import json
import random
import sys
from pathlib import Path

from ml.translator import COMPETITION_LEVELS, POS_ADJ, _latest_baseline, evaluate_custom_prospect

METRICS = ("impact_score", "ppg", "rpg", "apg", "spg", "bpg", "ts_pct", "mpg")


def profiles():
    rng = random.Random(2027)
    for level in COMPETITION_LEVELS:
        for pos, height, weight, reb, ast, blk in (
            ("G", 75, 190, 4, 6, 0.4),
            ("W", 79, 210, 7, 4, 0.9),
            ("B", 83, 235, 10, 2, 2.1),
        ):
            ages = [16, 17, 17, 18, 18, 19] if level.startswith("hs") or level == "ote" else [18, 19, 20, 21, 23, 26]
            rng.shuffle(ages)
            for index in range(6):
                age = ages[index]
                quality = [0.45, 0.7, 0.95, 1.15, 1.4, 1.65][index]
                size = height + rng.uniform(-3, 3)
                yield {
                    "name": "Synthetic prospect", "competition_level": level, "pos_group": pos,
                    "age": age, "height_in": size, "wingspan_in": size + rng.uniform(0, 8),
                    "weight_lbs": weight + rng.uniform(-20, 20),
                    "ppg": (13 + 8 * quality) * quality,
                    "rpg": reb * rng.uniform(0.5, 1.5), "apg": ast * rng.uniform(0.45, 1.65),
                    "spg": rng.uniform(0.4, 2.5), "bpg": blk * rng.uniform(0.25, 2),
                    "tov": rng.uniform(0.8, 4.5), "fg_pct": rng.uniform(38, 64),
                    "fg3_pct": rng.uniform(18, 44), "ft_pct": rng.uniform(58, 91),
                    "fg3a": rng.uniform(0, 8), "mpg": rng.uniform(18, 36),
                    **{key: rng.uniform(3, 10) for key in ("athleticism", "defense_versatility", "shot_creation", "bbiq")},
                }


def export_prospect_web(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)

    def save(name, data):
        (output / (name + ".json")).write_text(
            json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf8")

    baseline = _latest_baseline()
    save("prospect-translation", {
        "levels": COMPETITION_LEVELS, "positions": POS_ADJ,
        "baseline": {key: value for key, value in baseline.items() if key.startswith(("avg_", "std_"))},
        "metrics": METRICS,
    })
    comp_ids = set()
    for model in ("legacy", "adaptive"):
        samples, comps = [], {}
        for index, payload in enumerate(profiles(), 1):
            result = evaluate_custom_prospect(payload, model, include_drivers=False)
            projection = result["projection"]
            refs = []
            for comp in projection["comps"]:
                comp_ids.add(comp["player_id"])
                ref = f'{comp["player_id"]}-{comp["comp_season"]}'
                if ref not in comps:
                    comps[ref] = {**comp, "trajectory": []}
                refs.append(ref)
            samples.append({
                "position": payload["pos_group"], "height": payload["height_in"],
                "weight": payload["weight_lbs"], "anchor": result["translated_rookie_stats"],
                "future": [[point["survival_rate"], *[
                    [point["metrics"][metric][band] for band in ("floor", "median", "ceiling")]
                    for metric in METRICS]] for point in projection["projection"]],
                "tiers": [tier["probability"] for tier in projection["tier_probabilities"]],
                "comps": refs,
            })
            if index % 24 == 0:
                print(f"{model}: {index} synthetic profiles", flush=True)
        save("prospect-web-" + model, {"samples": samples, "comps": comps})
    return comp_ids


if __name__ == "__main__":
    export_prospect_web(sys.argv[1])
