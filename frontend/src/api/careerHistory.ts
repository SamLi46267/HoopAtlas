import type { HistoricalComp, ProjectionPoint, ProjectionResponse } from '../types';

export const CAREER_METRICS = ['impact_score', 'ppg', 'rpg', 'apg', 'spg', 'bpg', 'ts_pct', 'mpg'] as const;

export type CareerSeason = {
  season: number;
  age: number;
  season_label?: string;
} & Partial<Record<(typeof CAREER_METRICS)[number], number>>;

export function careerPoints(seasons: CareerSeason[]): ProjectionPoint[] {
  return [...seasons].sort((a, b) => a.season - b.season).map(season => ({
    season: season.season,
    season_label: season.season_label ?? `${season.season - 1}-${String(season.season).slice(-2)}`,
    age: season.age,
    is_projected: false,
    survival_rate: 100,
    metrics: Object.fromEntries(CAREER_METRICS.flatMap(key => {
      const value = season[key];
      return typeof value === 'number' && Number.isFinite(value)
        ? [[key, { floor: value, median: value, ceiling: value }]] : [];
    })),
  }));
}

export function actualPoints(projection: ProjectionResponse, career?: CareerSeason[]) {
  return career?.length ? careerPoints(career) : projection.history;
}

export function forecastPoints(projection: ProjectionResponse, actual: ProjectionPoint[]) {
  const anchor = actual.find(point => point.season === projection.current_season);
  return anchor ? [anchor, ...projection.projection] : projection.projection;
}

export function alignmentKey(point: ProjectionPoint, projection: ProjectionResponse, mode: 'offset' | 'age') {
  return mode === 'age' ? point.age : point.season - projection.current_season;
}

export function alignedComp(comp: HistoricalComp, anchor: number, metric: string, seasons: CareerSeason[]) {
  const values = new Map<number, number>();
  const add = (year: number, value: unknown) => {
    if (typeof value === 'number' && Number.isFinite(value)) values.set(year, value);
  };
  add(anchor, comp.base_stats[metric]);
  for (const point of comp.trajectory) add(anchor + point.year_offset, point[metric]);
  for (const point of seasons) add(anchor + point.season - comp.comp_season, point[metric as keyof CareerSeason]);
  return values;
}
