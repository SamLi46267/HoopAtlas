from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CustomProspectRequest(BaseModel):
    name: str = Field(default="Custom Prospect", max_length=80)
    competition_level: str = Field(default="hs_elite")
    age: int = Field(default=18, ge=16, le=26)
    pos_group: str = Field(default="W")
    height_in: float = Field(default=79.0, ge=67.0, le=90.0)
    wingspan_in: Optional[float] = Field(default=83.0, ge=68.0, le=98.0)
    weight_lbs: Optional[float] = Field(default=210.0, ge=140.0, le=320.0)
    mpg: float = Field(default=32.0, ge=8.0, le=42.0)
    ppg: float = Field(default=22.5, ge=0.0, le=55.0)
    rpg: float = Field(default=7.2, ge=0.0, le=25.0)
    apg: float = Field(default=4.1, ge=0.0, le=18.0)
    spg: float = Field(default=1.6, ge=0.0, le=7.0)
    bpg: float = Field(default=1.1, ge=0.0, le=8.0)
    tov: float = Field(default=2.6, ge=0.0, le=10.0)
    fg_pct: float = Field(default=49.0, ge=20.0, le=80.0)
    fg3_pct: float = Field(default=36.5, ge=0.0, le=65.0)
    ft_pct: float = Field(default=80.0, ge=30.0, le=98.0)
    fga: Optional[float] = Field(default=None, ge=1.0, le=40.0)
    fg3a: Optional[float] = Field(default=5.0, ge=0.0, le=15.0)
    fta: Optional[float] = Field(default=None, ge=0.0, le=22.0)
    athleticism: float = Field(default=7.5, ge=1.0, le=10.0)
    defense_versatility: float = Field(default=6.8, ge=1.0, le=10.0)
    shot_creation: float = Field(default=7.2, ge=1.0, le=10.0)
    bbiq: float = Field(default=7.0, ge=1.0, le=10.0)


class QuizEvaluateRequest(BaseModel):
    answers: Dict[str, Any] = Field(default_factory=dict)
    era_filter: str = Field(default="all")  # "all" | "active" | "2000s" | "2010s" | "2020s"


class WhatIfRequest(BaseModel):
    delta_fg3_pct: float = Field(default=0.0, ge=-15.0, le=20.0)
    delta_ts_pct: float = Field(default=0.0, ge=-12.0, le=15.0)
    delta_apg: float = Field(default=0.0, ge=-5.0, le=8.0)
    delta_tov: float = Field(default=0.0, ge=-3.0, le=3.0)
    delta_bpg: float = Field(default=0.0, ge=-2.0, le=2.0)
    delta_stocks: float = Field(default=0.0, ge=-2.0, le=4.0)
    delta_mpg: float = Field(default=0.0, ge=-10.0, le=12.0)


class CompareRequest(BaseModel):
    player_ids: List[str] = Field(..., min_length=1, max_length=3)
