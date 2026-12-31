import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.playstyle import DNA_DIMS, evaluate_playstyle_quiz, starter_pool


def test_historical_quiz_pool_and_era_filter():
    pool = starter_pool()
    historical = [row for row in pool if row.get("quiz_era") == "1990s"]
    names = {row["full_name"] for row in historical}
    assert {"Michael Jordan", "Hakeem Olajuwon", "Charles Barkley", "David Robinson"} <= names
    assert len(historical) >= 200
    assert all(row["starter_seasons_hist"] >= 2 and 1990 <= int(row["prime_years"][:4]) <= 1999
               and all(0 <= row[dim] <= 100 for dim in DNA_DIMS) for row in historical)
    result = evaluate_playstyle_quiz({}, "1990s")
    assert result["pool_size"] == len(historical)
    assert len(result["top_matches"]) == 3
    assert all(match["full_name"] in names and int(match["prime_years"][:4]) < 2000
               for match in result["top_matches"])
    combined = evaluate_playstyle_quiz({}, "all")
    assert combined["pool_size"] == len({row["player_id"] for row in pool if row["is_stable_starter"]})
    assert len({match["player_id"] for match in combined["top_matches"]}) == 3
    active = evaluate_playstyle_quiz({}, "active")
    assert all(match["is_active_starter"] for match in active["top_matches"])
