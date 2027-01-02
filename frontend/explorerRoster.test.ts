import assert from 'node:assert/strict';
import { test } from 'node:test';
import { explorerRoster, type SeasonRow } from './src/api/explorerRoster.ts';

test('Explorer keeps current seasons and picks a single reliable historical peak', () => {
  const season = (player_id: string, year: number, impact: number, limited = false) => ({
    player_id, season: year, latest_season: player_id === 'active' ? 2027 : 2010,
    impact_score: impact, gp: 50, nba_tier: { limited, rookie: year === 2008 ? 'elite' : null },
  } as SeasonRow);
  const rows = [
    season('active', 2026, 8), season('active', 2027, 4),
    season('past', 2008, 6), season('past', 2009, 7), season('past', 2010, 9, true),
    season('brief', 2010, 1, true),
  ];
  const { previews, rookies } = explorerRoster(rows, 2027);
  assert.deepEqual(previews, [rows[1], rows[3], rows[5]]);
  assert.deepEqual(rookies, [rows[2]]);
});
