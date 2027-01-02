"""FastAPI backend for HoopAtlas v2 (GZip, Caching, Draft-Aware Projections, What-If & Compare)."""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.schemas import CompareRequest, CustomProspectRequest, QuizEvaluateRequest, WhatIfRequest
from api.agent import router as agent_router
from data.db import get_connection, get_meta
from data.research import CURRENT, research_connection
from ml.nba_tiers import ROOKIE_SHARE, nba_tier, rookie_eligible
from ml.train_omni import ARTIFACT, REPORT, VERSION
from ml.replay_omni import REPLAY_PATH, add_tier_replays
from data.ingest import enrich_player_profile, refresh_current_season
from ml.playstyle import DIM_LABELS, DNA_DIMS, evaluate_playstyle_quiz, load_questions
from ml.predictor import predict_career, predict_what_if
from ml.translator import COMPETITION_LEVELS, evaluate_custom_prospect

METRICS_PATH = ROOT / "data" / "models" / "model_metrics.json"
ForecastModel = Literal["legacy", "omnicourt", "adaptive", "boosting", "ridge", "comps", "aging"]
_PROJECTION_CACHE: dict[tuple, dict] = {}

app = FastAPI(title="HoopAtlas API", version="2.0.0")
app.include_router(agent_router)

app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _fetch_player_and_seasons(player_id: str, enrich_if_needed: bool = False, rookie: bool = False):
    conn = research_connection()
    try:
        p = conn.execute("SELECT * FROM players WHERE player_id = ?", (player_id,)).fetchone()
        if not p:
            raise HTTPException(status_code=404, detail="Player not found")
        if enrich_if_needed and not player_id.startswith("dbb-") and (not p["enriched"] or not p["draft_info"]):
            writer = get_connection()
            try:
                enrich_player_profile(player_id, writer)
            finally:
                writer.close()
            p = conn.execute("SELECT * FROM players WHERE player_id = ?", (player_id,)).fetchone()
        seasons = [
            {**dict(s), "season_label": f"{s['season'] - 1}-{str(s['season'])[-2:]}"}
            for s in conn.execute(
                "SELECT * FROM player_seasons WHERE player_id = ? ORDER BY season ASC",
                (player_id,),
            ).fetchall()
        ]
        if rookie:
            first = next((season for season in seasons if season["gp"] > 0), None)
            if not first or not rookie_eligible(first, dict(p)):
                raise HTTPException(status_code=422, detail="Rookie season not confirmed in the archive")
            seasons = [first]
        dna_row = conn.execute("SELECT * FROM player_dna WHERE player_id = ?", (player_id,)).fetchone()
        return dict(p), seasons, (dict(dna_row) if dna_row else None)
    finally:
        conn.close()


def _format_dna(dna_row: Optional[dict]) -> Optional[dict]:
    if not dna_row:
        return None
    return {
        "scores": {d: float(dna_row[d]) for d in DNA_DIMS},
        "dim_labels": DIM_LABELS,
        "archetype_en": dna_row["archetype_en"],
        "archetype_zh": dna_row["archetype_zh"],
        "pos_score": dna_row["pos_score"],
        "prime_years": dna_row["prime_years"],
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "version": "2.0.0"}


@app.get("/api/stats/summary")
def stats_summary(response: Response):
    response.headers["Cache-Control"] = "public, max-age=60"
    conn = research_connection()
    try:
        total_ps = conn.execute("SELECT COUNT(*) FROM player_seasons").fetchone()[0]
        total_players = conn.execute("SELECT COUNT(*) FROM players").fetchone()[0]
        stable_starters = conn.execute("SELECT COUNT(*) FROM players WHERE is_stable_starter = 1").fetchone()[0]
        active_starters = conn.execute("SELECT COUNT(*) FROM players WHERE is_active_starter = 1").fetchone()[0]
        draft_enriched = conn.execute("SELECT COUNT(*) FROM players WHERE draft_pick IS NOT NULL").fetchone()[0]
        seasons_min, seasons_max = conn.execute("SELECT min(season), max(season) FROM player_seasons").fetchone()
        last_sync = get_meta(conn, "last_sync_utc", "")
    finally:
        conn.close()

    model_metrics = {}
    if METRICS_PATH.exists():
        model_metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    return {
        "total_player_seasons": total_ps,
        "total_players": total_players,
        "stable_starters": stable_starters,
        "active_starters": active_starters,
        "draft_enriched": draft_enriched,
        "season_range": f"{seasons_min - 1}-{str(seasons_min)[-2:]} to {seasons_max - 1}-{str(seasons_max)[-2:]}",
        "seasons_min": seasons_min,
        "seasons_max": seasons_max,
        "last_sync_utc": last_sync,
        "model_metrics": model_metrics,
        "research_version": VERSION if ARTIFACT.exists() and REPORT.exists() else None,
        "competition_levels": [
            {"key": k, "label_en": v["label_en"], "label_zh": v["label_zh"]}
            for k, v in COMPETITION_LEVELS.items()
        ],
    }


@app.get("/api/models/research")
def research_report():
    if not REPORT.is_file() or not ARTIFACT.is_file():
        raise HTTPException(status_code=503, detail="Research model unavailable")
    return json.loads(REPORT.read_text(encoding="utf8"))


@lru_cache(maxsize=1)
def _read_replay(modified_ns):
    report = json.loads(REPLAY_PATH.read_text(encoding="utf8"))
    add_tier_replays(report)
    return report


def _replay_report():
    if not REPLAY_PATH.is_file():
        raise HTTPException(status_code=503, detail="Career replay unavailable")
    return _read_replay(REPLAY_PATH.stat().st_mtime_ns)


@app.get("/api/models/replays")
def replay_catalog():
    report = _replay_report()
    return {
        "targets": report["targets"],
        "origins": {year: row["sample"] for year, row in report["origins"].items()},
        "min_games": report["min_games"], "min_minutes": report["min_minutes"],
        "cases": [{key: case[key] for key in ("player_id", "name", "origin", "season_number", "age")}
                  for case in report["cases"]],
    }


@app.get("/api/models/replays/{origin}/{player_id}")
def career_replay(origin: int, player_id: str):
    report = _replay_report()
    case = next((row for row in report["cases"] if row["origin"] == origin and row["player_id"] == player_id), None)
    if case is None:
        raise HTTPException(status_code=404, detail="Replay case not found")
    cohort = report["origins"][str(origin)]
    return {**case, "sample": cohort["sample"], "horizons": cohort["horizons"]}


@app.get("/api/players")
def list_players(
    search: str = Query(default=""),
    season: Optional[int] = Query(default=None),
    pos_group: Optional[str] = Query(default=None),
    stable_starters_only: bool = Query(default=False),
    sort_by: str = Query(default="impact_score"),
    order: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=30, ge=1, le=100),
    rookies_only: bool = Query(default=False),
    pool: Literal["current", "historical", "mixed", "prime"] = "mixed",
    prime: bool = False,
):
    allowed_sorts = {
        "impact_score": "ps.impact_score",
        "ppg": "ps.ppg",
        "rpg": "ps.rpg",
        "apg": "ps.apg",
        "spg": "ps.spg",
        "bpg": "ps.bpg",
        "ts_pct": "ps.ts_pct",
        "mpg": "ps.mpg",
        "age": "ps.age",
        "full_name": "p.full_name",
    }
    sort_col = allowed_sorts.get(sort_by, "ps.impact_score")
    sort_dir = "ASC" if order.lower() == "asc" else "DESC"

    conn = research_connection()
    try:
        where_clauses = ["1=1"]
        params: list = []
        first_appearance = """NOT EXISTS (
            SELECT 1 FROM player_seasons prior WHERE prior.player_id = ps.player_id
            AND prior.season < ps.season AND prior.gp > 0
        )"""
        if pool in ("current", "historical"):
            where_clauses.append("p.latest_season = ?" if pool == "current" else "p.latest_season < ?")
            params.append(CURRENT)
        if rookies_only and pool in ("historical", "prime") and season is None:
            where_clauses.append("""(ps.player_id, ps.season) IN (
                SELECT player_id, MIN(season) FROM player_seasons WHERE gp > 0 GROUP BY player_id
            )""")
            first_appearance = "1"
        elif rookies_only:
            where_clauses.append(first_appearance)
            if season is None:
                season = CURRENT

        if season is not None:
            where_clauses.append("ps.season = ?")
            params.append(season)
        elif not rookies_only and (pool == "prime" or (prime and pool != "current")):
            best_season = """(
                SELECT best.season FROM player_seasons best WHERE best.player_id = p.player_id
                ORDER BY (best.minutes >= 350) DESC, best.impact_score DESC, best.gp DESC, best.season DESC
                LIMIT 1
            )"""
            if pool == "mixed":
                best_season = f"CASE WHEN p.latest_season = ? THEN p.latest_season ELSE {best_season} END"
                params.append(CURRENT)
            where_clauses.append(f"ps.season = {best_season}")
        elif not rookies_only:
            where_clauses.append("ps.season = p.latest_season")

        if search.strip():
            where_clauses.append("LOWER(p.full_name) LIKE ?")
            params.append(f"%{search.strip().lower()}%")

        if pos_group and pos_group.upper() in ("G", "W", "B"):
            where_clauses.append("p.pos_group = ?")
            params.append(pos_group.upper())

        if stable_starters_only:
            where_clauses.append("(p.is_stable_starter = 1 OR p.is_active_starter = 1)")

        where_sql = " AND ".join(where_clauses)
        total = 0 if rookies_only else conn.execute(
            f"SELECT COUNT(*) FROM player_seasons ps JOIN players p ON p.player_id = ps.player_id WHERE {where_sql}",
            params,
        ).fetchone()[0]

        offset = (page - 1) * limit
        rows = conn.execute(
            f"""
            SELECT
                p.player_id, p.full_name, p.position, p.pos_group, p.headshot_url,
                p.draft_info, p.draft_pick, p.height_in, p.weight_lbs,
                p.starter_seasons_hist, p.is_stable_starter, p.is_active_starter,
                ps.season, ps.team, ps.age, ps.experience, ps.gp, ps.mpg, ps.minutes,
                p.debut_year, p.draft_year, {first_appearance} AS first_appearance,
                ps.ppg, ps.rpg, ps.apg, ps.spg, ps.bpg, ps.tov,
                ps.fg_pct, ps.fg3_pct, ps.ft_pct, ps.ts_pct, ps.rts_pct, ps.impact_score,
                d.archetype_en, d.archetype_zh
            FROM player_seasons ps
            JOIN players p ON p.player_id = ps.player_id
            LEFT JOIN player_dna d ON d.player_id = p.player_id
            WHERE {where_sql}
            ORDER BY {sort_col} {sort_dir}, p.player_id
            LIMIT ? OFFSET ?
            """,
            [*params, -1 if rookies_only else limit, 0 if rookies_only else offset],
        ).fetchall()

        items = []
        for r in rows:
            item = dict(r)
            rookie = item.pop("first_appearance") and rookie_eligible(item, item)
            if rookies_only and not rookie:
                continue
            item["nba_tier"] = nba_tier(item, rookie)
            item["season_label"] = f"{r['season'] - 1}-{str(r['season'])[-2:]}"
            item["is_stable_starter"] = bool(item["is_stable_starter"])
            item["is_active_starter"] = bool(item["is_active_starter"])
            items.append(item)

        if rookies_only:
            if sort_by == "rookie_tier":
                items.sort(key=lambda item: ROOKIE_SHARE[item["nba_tier"]["rookie"]], reverse=sort_dir == "DESC")
            total = len(items)
            items = items[offset:offset + limit]
        return {"total": total, "page": page, "limit": limit, "items": items}
    finally:
        conn.close()


@app.get("/api/players/{player_id}")
def get_player(player_id: str):
    p, seasons, dna_row = _fetch_player_and_seasons(player_id, enrich_if_needed=True)
    p["is_stable_starter"] = bool(p["is_stable_starter"])
    p["is_active_starter"] = bool(p["is_active_starter"])
    return {"player": p, "seasons": seasons, "dna": _format_dna(dna_row)}


@app.get("/api/players/{player_id}/projection")
def get_player_projection(player_id: str, model: ForecastModel = "legacy", rookie: bool = False):
    key = (player_id, model, rookie, VERSION, ARTIFACT.stat().st_mtime_ns if ARTIFACT.is_file() else None)
    if key in _PROJECTION_CACHE:
        return _PROJECTION_CACHE[key]
    p, seasons, _ = _fetch_player_and_seasons(player_id, rookie=rookie)
    if not seasons:
        raise HTTPException(status_code=404, detail="No season stats found for player")

    apply_shrink = len(seasons) <= 2 or seasons[-1]["minutes"] < 1100
    proj = predict_career(
        history=seasons,
        pos_group=p["pos_group"] or "W",
        player_name=p["full_name"],
        exclude_player_id=player_id,
        apply_rookie_shrinkage=apply_shrink,
        comp_blend_weight=0.40,
        bio=p,
        model=model,
    )
    if len(_PROJECTION_CACHE) > 256:
        _PROJECTION_CACHE.clear()
    _PROJECTION_CACHE[key] = proj
    return proj


@app.post("/api/players/{player_id}/what-if")
def player_what_if(player_id: str, req: WhatIfRequest, model: ForecastModel = "legacy", rookie: bool = False):
    p, seasons, _ = _fetch_player_and_seasons(player_id, rookie=rookie)
    if not seasons:
        raise HTTPException(status_code=404, detail="No season stats found for player")

    return predict_what_if(
        history=seasons,
        pos_group=p["pos_group"] or "W",
        player_name=p["full_name"],
        adjustments=req.model_dump(),
        exclude_player_id=player_id,
        bio=p,
        model=model,
    )


@app.post("/api/compare")
def compare_players(req: CompareRequest, model: ForecastModel = "legacy", rookie: bool = False):
    results = []
    for pid in req.player_ids[:3]:
        p, seasons, dna_row = _fetch_player_and_seasons(pid, rookie=rookie)
        if not seasons:
            continue
        proj = get_player_projection(pid, model, rookie)
        p["is_stable_starter"] = bool(p["is_stable_starter"])
        p["is_active_starter"] = bool(p["is_active_starter"])
        results.append(
            {
                "player": p,
                "latest_season": seasons[-1],
                "dna": _format_dna(dna_row),
                "projection": proj,
                "career": _fetch_player_and_seasons(pid)[1] if rookie else seasons,
            }
        )
    return {"players": results}


@app.post("/api/prospect/evaluate")
def evaluate_prospect(req: CustomProspectRequest, model: ForecastModel = "legacy"):
    return evaluate_custom_prospect(req.model_dump(), model=model)


@app.get("/api/quiz/questions")
def get_quiz_questions(response: Response):
    response.headers["Cache-Control"] = "public, max-age=300"
    return load_questions()


@app.post("/api/quiz/evaluate")
def evaluate_quiz(req: QuizEvaluateRequest):
    if req.era_filter not in ("all", "active", "1990s", "2000s", "2010s", "2020s"):
        raise HTTPException(status_code=400, detail="Invalid era_filter")
    return evaluate_playstyle_quiz(req.answers, era_filter=req.era_filter)


@app.post("/api/admin/refresh-current")
def refresh_current():
    try:
        summary = refresh_current_season()
        _PROJECTION_CACHE.clear()
        return {"status": "ok", "summary": summary}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
