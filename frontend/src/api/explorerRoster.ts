import type { PlayerRow } from '../types';

export type SeasonRow = PlayerRow & { latest_season: number };

export function primeStat(value: number, key: keyof PlayerRow) {
  if (!Number.isFinite(value)) return null;
  return Number((key === 'ts_pct' ? value * 100 : value).toFixed(key === 'gp' ? 0 : 1));
}

export function explorerRoster(rows: SeasonRow[], current: number) {
  const previews = new Map<string, SeasonRow>();
  const active = new Map<string, SeasonRow>();
  const rookies: SeasonRow[] = [];
  for (const row of rows) {
    if (row.nba_tier.rookie) rookies.push(row);
    if (row.season === current) active.set(row.player_id, row);
    const best = previews.get(row.player_id);
    if (!best || (
      Number(best.nba_tier.limited) - Number(row.nba_tier.limited) ||
      row.impact_score - best.impact_score ||
      row.gp - best.gp ||
      row.season - best.season
    ) > 0) previews.set(row.player_id, row);
  }
  const prime = [...previews.values()];
  return { prime, previews: prime.map(row => active.get(row.player_id) ?? row), rookies };
}
