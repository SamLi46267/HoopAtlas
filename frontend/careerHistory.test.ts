import assert from 'node:assert/strict';
import { test } from 'node:test';
import { actualPoints, alignedComp, alignmentKey, careerPoints, forecastPoints } from './src/api/careerHistory.ts';
import type { HistoricalComp, ProjectionResponse } from './src/types/index.ts';

const seasons = [
  { season: 2009, age: 30, ppg: 25, ts_pct: 0.6 },
  { season: 1999, age: 20, ppg: 0 },
  { season: 2001, age: 22, ppg: 15 },
];

test('full history includes old seasons, missing stats and real zeros', () => {
  const history = careerPoints(seasons);
  assert.deepEqual(history.map(point => point.season), [1999, 2001, 2009]);
  assert.equal(history[0].metrics.ppg.median, 0);
  assert.equal(history[0].metrics.bpg, undefined);
  assert.equal(history[2].metrics.ts_pct.median, 0.6);
});

test('historical forecasts keep their baseline, not the last observed season', () => {
  const points = careerPoints(seasons);
  const projection = { current_season: 2001, history: [points[1]], projection: [{ ...points[2], is_projected: true }] } as ProjectionResponse;
  const actual = actualPoints(projection, seasons);
  assert.equal(actual.length, 3);
  assert.equal(actualPoints(projection)[0].season, 2001);
  assert.equal(forecastPoints(projection, actual)[0].season, 2001);
  assert.equal(alignmentKey(actual[0], projection, 'offset'), -2);
  assert.equal(alignmentKey(actual[0], projection, 'age'), 20);
});

test('comp careers align the match and include pre-match and later actual seasons', () => {
  const comp = { comp_season: 2001, base_stats: { ppg: 17 }, trajectory: [{ year_offset: 1, ppg: 19 }] } as HistoricalComp;
  const values = alignedComp(comp, 2027, 'ppg', seasons);
  assert.equal(values.get(2025), 0);
  assert.equal(values.get(2027), 15);
  assert.equal(values.get(2028), 19);
  assert.equal(values.get(2035), 25);
  assert.equal(values.get(2026), undefined);
});
