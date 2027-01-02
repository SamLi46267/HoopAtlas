"""Season-local NBA roles, distinct from the trained five-year outcome classes."""

from data.research import FIRST, RESEARCH
from ml.features import TARGETS

AGE_SHARE = {"bench": 0.0, "starter": 0.05, "all_star": 0.20, "star": 0.35, "superstar": 0.60}
ROOKIE_SHARE = {"developing": 0.0, "rotation": 0.025, "starter": 0.10, "standout": 0.25, "elite": 0.55}
DEVELOPMENT_METRICS = ("impact_score", "ppg")
MAX_FORECAST_AGE = 45


def forecast_horizons(age):
    return range(1, max(0, min(10, MAX_FORECAST_AGE - age)) + 1)


def performance_tier(impact, mpg):
    if impact >= 6.5:
        return "superstar"
    if impact >= 5.2:
        return "star"
    if impact >= 4.2:
        return "all_star"
    return "starter" if mpg >= 24 or impact >= 1.8 else "bench"


def rookie_tier(row):
    minutes, impact, points, mpg = row["minutes"], row["impact_score"], row["ppg"], row["mpg"]
    if minutes >= 600 and (impact >= 4.2 or (points >= 19 and mpg >= 24)):
        return "elite"
    if minutes >= 350 and (impact >= 1 or points >= 15):
        return "standout"
    if mpg >= 24 or (minutes >= 350 and impact >= -0.5):
        return "starter"
    return "rotation" if mpg >= 14 else "developing"


def career_tier(history, bio):
    row = history[-1]
    first = not any(season["gp"] > 0 for season in history[:-1])
    return nba_tier(row, first and rookie_eligible(row, bio))


def rookie_eligible(row, bio):
    if not row["gp"] or (bio.get("debut_year") or FIRST) < FIRST - 1:
        return False
    if row["season"] == 2001 and not RESEARCH.is_file():
        return bio.get("draft_year") == 2000 or bio.get("debut_year") in (2000, 2001)
    return row["season"] > FIRST or bio.get("draft_year") == FIRST - 1


def nba_tier(row, rookie=False):
    minutes, age = row["minutes"], row["age"]
    impact, mpg = row["impact_score"], row["mpg"]
    limited = minutes < 350
    level = performance_tier(0 if limited else impact, mpg)
    high_upside = (
        age <= 23 and minutes >= 600 and mpg >= 24
        and (impact >= 4.2 or row["ppg"] >= 19 + 2 * max(0, age - 20))
    )
    return {"level": level, "rookie": rookie_tier(row) if rookie else None,
            "high_upside": high_upside, "limited": limited}


def development_weight(tier, row):
    if not tier or tier["limited"]:
        return 0.0
    share = AGE_SHARE[tier["level"]] + (0.35 if tier["high_upside"] else 0)
    share = max(share, ROOKIE_SHARE.get(tier["rookie"], 0))
    sample = min(1.0, (row["minutes"] - 350) / 550)
    runway = min(1.0, max(0.25, (32 - row["age"]) / 8))
    return round(share * sample * runway, 4)


def blend_development(base, aging, weight):
    for metric in DEVELOPMENT_METRICS:
        index = TARGETS.index(metric)
        base[..., index, :] = (1 - weight) * base[..., index, :] + weight * aging[..., index, :]


def tier_summary(tier, weight, trajectory):
    if not tier:
        return {}
    if not trajectory:
        return {"nba_tier": {**tier, "development_weight": 0.0}}
    peak = max(trajectory, key=lambda point: point["metrics"]["impact_score"]["median"])
    metrics = peak["metrics"]
    level = performance_tier(metrics["impact_score"]["median"], metrics["mpg"]["median"])
    return {"nba_tier": {**tier, "peak": level, "development_weight": weight}}


def adjust_rim_protection(result, history, block_delta=0.0):
    if not result.get("nba_tier") or result["forecast_model"] not in ("legacy", "adaptive"):
        return result
    recent = history[-4:]
    if recent[-1]["age"] > 26:
        return result
    qualifying = [row for row in recent if row["minutes"] >= 500 and row["bpg"] >= 2.8
                  and row["blk36"] >= 3.4]
    if len(qualifying) < 3 or qualifying[-1] is not recent[-1]:
        return result

    minutes = sum(row["minutes"] for row in recent)
    rate = sum(row["blk36"] * row["minutes"] for row in recent) / minutes
    rate = max(0.0, rate + block_delta * 36 / recent[-1]["mpg"])
    reliability = min(0.95, minutes / 6000)
    shares = []
    for point in result["projection"]:
        metrics = point["metrics"]
        share = reliability * max(0, min(1, (35 - point["age"]) / 8))
        blocks = metrics["bpg"]
        projected = rate * metrics["mpg"]["median"] / 36
        shift = share * (projected - blocks["median"])
        metrics["bpg"] = {key: round(max(0.0, value + shift), 2) for key, value in blocks.items()}
        shares.append(round(share, 4))
    result["rim_protection"] = {"blocks_per_36": round(rate, 2), "shares": shares}
    return result
