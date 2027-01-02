import type { PlayerRow } from '../types';

export type SeasonRow = PlayerRow & { latest_season: number };

export function explorerRoster(rows: SeasonRow[], current: number) {
  const previews = new Map<string, SeasonRow>();
  const rookies: SeasonRow[] = [];
  for (const row of rows) {
    if (row.nba_tier.rookie) rookies.push(row);
    if (row.latest_season === current && row.season !== current) continue;
    const best = previews.get(row.player_id);
    if (!best || (
      Number(best.nba_tier.limited) - Number(row.nba_tier.limited) ||
      row.impact_score - best.impact_score ||
      row.gp - best.gp ||
      row.season - best.season
    ) > 0) previews.set(row.player_id, row);
  }
  return { previews: [...previews.values()], rookies };
}
