import type { CustomProspectResponse, ForecastModel, HistoricalComp, MetricBand, ProjectionResponse } from '../types';
import { capForecastAge } from './forecastAge';

type Numbers = Record<string, number>;
type Level = Record<'pts' | 'reb' | 'ast' | 'stl' | 'blk' | 'tov' | 'fg_pen' | 'fg3_pen' | 'mpg_base' | 'strength_bonus', number>
  & { label_en: string; label_zh: string };
type Triple = [number, number, number];
export type TranslationData = {
  levels: Record<string, Level>;
  positions: Record<string, Numbers>;
  baseline: Numbers;
  metrics: string[];
};
type Sample = {
  position: string;
  height: number;
  weight: number;
  anchor: Numbers;
  future: [number, ...Triple[]][];
  tiers: number[];
  comps: string[];
};
export type ForecastSamples = { samples: Sample[]; comps: Record<string, HistoricalComp> };

const clamp = (value: number, min: number, max: number) => Math.max(min, Math.min(max, value));
const round = (value: number, digits = 1) => Number(value.toFixed(digits));

export function translateProspect(payload: Record<string, any>, data: TranslationData) {
  const value = (key: string, fallback: number, min: number, max: number) => {
    const input = Number(payload[key] ?? fallback);
    if (!Number.isFinite(input)) throw new Error('Invalid prospect input');
    return clamp(input, min, max);
  };
  const name = String(payload.name || 'Custom Prospect').trim() || 'Custom Prospect';
  const level = Object.hasOwn(data.levels, payload.competition_level) ? payload.competition_level : 'hs_elite';
  const pos = Object.hasOwn(data.positions, payload.pos_group) ? payload.pos_group : 'W';
  const config = data.levels[level];
  const adjustment = data.positions[pos];
  const age = Math.trunc(value('age', 18, 16, 26));
  const height = value('height_in', 78, 67, 90);
  const wingspan = value('wingspan_in', height + 3, 68, 98);
  const weight = value('weight_lbs', 210, 140, 320);
  const ape = wingspan - height;
  const athleticism = value('athleticism', 6.5, 1, 10);
  const defense = value('defense_versatility', 6, 1, 10);
  const creation = value('shot_creation', 6.5, 1, 10);
  const iq = value('bbiq', 6.5, 1, 10);
  const trait = (athleticism - 5.5) * 0.025 + (creation - 5.5) * 0.025 + (iq - 5.5) * 0.020;
  const defenseBoost = (defense - 5.5) * 0.04 + ape * 0.015;
  const input = {
    ppg: value('ppg', 20, 0, 55), rpg: value('rpg', 7, 0, 25),
    apg: value('apg', 4, 0, 18), spg: value('spg', 1.5, 0, 7),
    bpg: value('bpg', 1, 0, 8), tov: value('tov', 2.5, 0, 10),
    fg_pct: value('fg_pct', 48, 20, 80), fg3_pct: value('fg3_pct', 36, 0, 65),
    ft_pct: value('ft_pct', 78, 30, 98),
  };
  const fg = input.fg_pct / 100, three = input.fg3_pct / 100, ft = input.ft_pct / 100;
  const threeAttempts = value('fg3a', 4.5, 0, 15);
  const attempts = value('fga', Math.max(1, input.ppg / Math.max(0.7, 2 * fg)), 1, 40);
  const freeAttempts = value('fta', attempts * 0.30, 0, 22);
  const ageFactor = clamp(1 + (19 - age) * 0.025, 0.94, 1.08);
  const size = clamp(1 + (ape - 3) * 0.014, 0.92, 1.09);
  const ppg = clamp(input.ppg * config.pts * adjustment.pts * (1 + trait) * ageFactor, 2, 28.5);
  const rpg = clamp(input.rpg * config.reb * adjustment.reb * size, 1.2, 13);
  const apg = clamp(input.apg * config.ast * adjustment.ast * (1 + (iq - 5.5) * 0.028), 0.5, 9.5);
  const spg = clamp(input.spg * config.stl * adjustment.stl * (1 + defenseBoost), 0.3, 2.5);
  const bpg = clamp(input.bpg * config.blk * adjustment.blk * size * (1 + defenseBoost), 0.1, 3.6);
  const tov = clamp(input.tov * config.tov * (1 - (iq - 5.5) * 0.02), 0.6, 4.8);
  const nbaThree = clamp(0.62 * (three + config.fg3_pen) + 0.38 * (0.18 + 0.23 * ft), 0.22, 0.44);
  const nbaFg = clamp(fg + config.fg_pen + (athleticism - 5.5) * 0.004, 0.35, 0.64);
  const nbaFt = clamp(ft - 0.02, 0.48, 0.92);
  const threeRate = clamp(threeAttempts / Math.max(1, attempts), 0.02, 0.85);
  const freeRate = clamp(freeAttempts / Math.max(1, attempts), 0.08, 0.85);
  const nbaAttempts = Math.max(2.5, attempts * config.pts * 0.98);
  const rawTs = clamp(ppg / Math.max(0.5, 2 * (nbaAttempts + 0.44 * nbaAttempts * freeRate)), 0.43, 0.68);
  const ts = clamp(0.55 * rawTs + 0.45 * (nbaFg + 0.5 * threeRate * nbaThree * 0.45 + 0.05 * nbaFt), 0.44, 0.67);
  const mpg = clamp(config.mpg_base + (ppg - 10) * 0.45 + (athleticism - 5.5) * 0.4 + (defense - 5.5) * 0.35, 14, 35);
  const scale = 36 / mpg;
  const baseline = data.baseline;
  const z = (key: string, stat: number, low: number, high: number) =>
    clamp((clamp(stat * scale, low, high) - baseline['avg_' + key]) / baseline['std_' + key], -3, 3.5);
  const impact = clamp(
    1.65 * z('pts36', ppg, 4, 34) + 1.15 * clamp((ts - baseline.avg_ts) / baseline.std_ts, -3, 3.5)
    + 1.05 * z('ast36', apg, 1, 12) + 0.65 * z('reb36', rpg, 2, 16)
    + 0.72 * z('stl36', spg, 0.3, 3.5) + 0.58 * z('blk36', bpg, 0.1, 4.8)
    - 0.75 * z('tov36', tov, 0.8, 5.5) + 0.14 * (mpg - 22) + config.strength_bonus * 0.45, -4.5, 8.5);
  const anchor = {
    nba_rookie_age: Math.max(19, age + (level.startsWith('hs') ? 1 : 0)),
    mpg: round(mpg), ppg: round(ppg), rpg: round(rpg), apg: round(apg), spg: round(spg),
    bpg: round(bpg), tov: round(tov), fg_pct: round(nbaFg * 100), fg3_pct: round(nbaThree * 100),
    ft_pct: round(nbaFt * 100), ts_pct: round(ts * 100), impact_score: round(impact, 2),
  };
  return {
    competition_level: level, competition_label_en: config.label_en, competition_label_zh: config.label_zh,
    input_summary: { name, age, pos_group: pos, height_in: height, wingspan_in: wingspan, ape_index: round(ape), ...input },
    translated_rookie_stats: anchor,
    weight,
  };
}

const scales: Numbers = {
  nba_rookie_age: 2.5, impact_score: 3, ppg: 7, rpg: 3, apg: 2.5, spg: 0.7,
  bpg: 0.9, mpg: 7, ts_pct: 7, fg3_pct: 7, tov: 1.5,
};
const bounds: Record<string, [number, number]> = {
  impact_score: [-5.5, 11.5], ppg: [0, 38], rpg: [0, 16.5], apg: [0, 13.5],
  spg: [0, 3.5], bpg: [0, 5], ts_pct: [0.35, 0.8], mpg: [0, 42],
};

export function estimateProspect(payload: Record<string, any>, model: ForecastModel, data: TranslationData,
  references: ForecastSamples, template: CustomProspectResponse): CustomProspectResponse {
  const translated = translateProspect(payload, data);
  const { translated_rookie_stats: anchor, input_summary: input, weight } = translated;
  const distances = references.samples.map(sample => ({
    sample,
    distance: Object.entries(scales).reduce((sum, [key, scale]) =>
      sum + ((sample.anchor[key] - (anchor as Numbers)[key]) / scale) ** 2, 0)
      + ((sample.height - input.height_in) / 5) ** 2 + ((sample.weight - weight) / 35) ** 2
      + (sample.position === input.pos_group ? 0 : 2),
  })).sort((left, right) => left.distance - right.distance).slice(0, 12);
  const neighbors = distances.map(({ sample, distance }) => ({ sample, weight: 1 / (0.12 + distance) ** 2 }));
  const total = neighbors.reduce((sum, neighbor) => sum + neighbor.weight, 0);
  if (!(total > 0)) throw new Error('No forecast references');
  const mean = (read: (sample: Sample) => number) =>
    neighbors.reduce((sum, { sample, weight }) => sum + read(sample) * weight, 0) / total;
  const current = (metric: string, stats: Numbers) => metric === 'ts_pct' ? stats[metric] / 100 : stats[metric];
  const season = template.projection.current_season;
  const age = anchor.nba_rookie_age;
  const seasonLabel = (year: number) => `${year - 1}-${String(year).slice(-2)}`;
  const metricRecord = (makeBand: (metric: string, index: number) => MetricBand) =>
    Object.fromEntries(data.metrics.map((metric, index) => [metric, makeBand(metric, index)]));
  const projection = Array.from({ length: 10 }, (_, horizon) => ({
    season: season + horizon + 1, season_label: seasonLabel(season + horizon + 1), age: age + horizon + 1,
    is_projected: true, survival_rate: round(clamp(mean(sample => sample.future[horizon][0]), 0, 100)),
    metrics: metricRecord((metric, index) => {
      const correction = (current(metric, anchor) - mean(sample => current(metric, sample.anchor))) * 0.55 * (1 - horizon / 10);
      const band = [0, 1, 2].map(offset => round(clamp(
        mean(sample => (sample.future[horizon][index + 1] as Triple)[offset]) + correction, ...bounds[metric]), 4));
      return { floor: Math.min(...band), median: band[1], ceiling: Math.max(...band) };
    }),
  }));
  const tiers = template.projection.tier_probabilities.map((tier, index) => ({
    ...tier, probability: mean(sample => sample.tiers[index]),
  }));
  const tierTotal = tiers.reduce((sum, tier) => sum + tier.probability, 0);
  let remaining = 100;
  tiers.forEach((tier, index) => {
    tier.probability = index === tiers.length - 1 ? round(remaining) : round(clamp(tier.probability / tierTotal * 100, 0, remaining));
    remaining -= tier.probability;
  });
  const referenceIds = [...new Set(neighbors.flatMap(({ sample }) => sample.comps))];
  const comps = referenceIds.map(id => references.comps[id]).filter(Boolean).map(comp => {
    const score = data.metrics.reduce((sum, key) => {
      const stat = comp.base_stats[key];
      if (!Number.isFinite(stat)) return sum;
      const normalized = key === 'ts_pct' ? stat * 100 : stat;
      return sum + ((normalized - (anchor as Numbers)[key]) / scales[key]) ** 2;
    }, 0) + ((comp.comp_age - age) / 2.5) ** 2 + (comp.pos_group === input.pos_group ? 0 : 2);
    return { ...comp, similarity_pct: round(100 * Math.exp(-Math.sqrt(score) / 5.5)) };
  }).sort((left, right) => right.similarity_pct - left.similarity_pct)
    .filter((comp, index, list) => list.findIndex(other => other.player_id === comp.player_id) === index).slice(0, 10);
  const estimated: ProjectionResponse = {
    player_name: input.name, pos_group: input.pos_group, current_age: age, current_season: season,
    forecast_model: model, web_approximation: true,
    history: [{ season, season_label: seasonLabel(season), age, is_projected: false, survival_rate: 100,
      metrics: metricRecord(metric => {
        const value = current(metric, anchor);
        return { floor: value, median: value, ceiling: value };
      }) }],
    projection, peak_impact_projected: Math.max(...projection.map(point => point.metrics.impact_score.median)),
    tier_probabilities: tiers, comps,
    scouting_report: { strengths_en: [], strengths_zh: [], swing_skills_en: [], swing_skills_zh: [], summary_en: '', summary_zh: '' },
    model_blend: { ml_weight: 0, comp_weight: 0, comp_pool_size: 0 },
  };
  return { ...translated, projection: capForecastAge(estimated) };
}
