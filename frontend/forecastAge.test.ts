import assert from 'node:assert/strict';
import { test } from 'node:test';
import { capForecastAge } from './src/api/forecastAge.ts';
import type { ProjectionPoint, ProjectionResponse } from './src/types/index.ts';

test('cached forecasts stop at age 45 without trimming actual history', () => {
  const point = (age: number, impact: number) => ({
    age, metrics: { impact_score: { median: impact }, mpg: { median: 30 } },
  } as ProjectionPoint);
  const result = {
    history: [point(40, 3)], projection: [point(44, 4), point(45, 5), point(46, 7)],
    peak_impact_projected: 7, contributions: [{}, {}, {}],
    nba_tier: { level: 'star', peak: 'superstar' },
    rim_protection: { blocks_per_36: 3, shares: [0.3, 0.2, 0.1] },
    scouting_report: {},
  } as ProjectionResponse;
  const capped = capForecastAge(result);
  assert.deepEqual(capped.projection.map(row => row.age), [44, 45]);
  assert.equal(capped.peak_impact_projected, 5);
  assert.equal(capped.nba_tier?.peak, 'all_star');
  assert.equal(capped.contributions?.length, 2);
  assert.equal(capped.rim_protection?.shares.length, 2);
  assert.equal(capped.history, result.history);
  assert.equal(result.projection.length, 3);
  const atLimit = capForecastAge({ ...result, history: [point(45, 3)], projection: [point(46, 7)] });
  assert.equal(atLimit.projection.length, 0);
  assert.equal(atLimit.peak_impact_projected, 3);
  assert.equal(capForecastAge(capped), capped);
});
