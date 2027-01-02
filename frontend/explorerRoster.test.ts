import assert from 'node:assert/strict';
import { test } from 'node:test';
import { explorerRoster, primeStat, type SeasonRow } from './src/api/explorerRoster.ts';

test('Prime compares true shooting fractions and box-score percentages in percentage points', () => {
  assert.equal(primeStat(0.6706, 'ts_pct'), 67.1);
  assert.equal(primeStat(53.89, 'fg_pct'), 53.9);
  assert.equal(primeStat(45.4, 'fg3_pct'), 45.4);
  assert.equal(primeStat(0, 'ft_pct'), 0);
  assert.equal(primeStat(NaN, 'apg'), null);
});

test('Prime chooses one reliable season per player, including active players and rookies', () => {
  const season = (player_id: string, year: number, impact: number, limited = false) => ({
    player_id, season: year, latest_season: ['active', 'rising', 'rookie'].includes(player_id) ? 2027 : 2010,
    impact_score: impact, gp: 50, nba_tier: { limited, rookie: year === 2008 || player_id === 'rookie' ? 'elite' : null },
  } as SeasonRow);
  const rows = [
    season('active', 2026, 8), season('active', 2027, 4),
    season('past', 2008, 6), season('past', 2009, 7), season('past', 2010, 9, true),
    season('brief', 2010, 1, true),
    season('rising', 2026, 3), season('rising', 2027, 7),
    season('rookie', 2027, 2, true),
  ];
  const { prime, previews, rookies } = explorerRoster(rows, 2027);
  assert.deepEqual(prime, [rows[0], rows[3], rows[5], rows[7], rows[8]]);
  assert.deepEqual(previews, [rows[1], rows[3], rows[5], rows[7], rows[8]]);
  assert.deepEqual(rookies, [rows[2], rows[8]]);
});
