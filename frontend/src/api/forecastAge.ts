import type { ProjectionResponse } from '../types';

export const MAX_FORECAST_AGE = 45;

export function capForecastAge(result: ProjectionResponse): ProjectionResponse {
  const projection = result.projection.filter(point => point.age <= MAX_FORECAST_AGE);
  if (projection.length === result.projection.length) return result;
  const peak = projection.reduce<(typeof projection)[number] | undefined>((best, point) =>
    !best || point.metrics.impact_score.median > best.metrics.impact_score.median ? point : best, undefined);
  const impact = peak?.metrics.impact_score.median ?? result.history.at(-1)?.metrics.impact_score.median ?? 0;
  const level = impact >= 6.5 ? 'superstar' : impact >= 5.2 ? 'star' : impact >= 4.2 ? 'all_star'
    : impact >= 1.8 || (peak?.metrics.mpg.median ?? 0) >= 24 ? 'starter' : 'bench';
  return {
    ...result,
    projection,
    peak_impact_projected: impact,
    contributions: result.contributions?.slice(0, projection.length),
    rim_protection: result.rim_protection && {
      ...result.rim_protection, shares: result.rim_protection.shares.slice(0, projection.length),
    },
    nba_tier: result.nba_tier && { ...result.nba_tier, peak: peak ? level : undefined },
    scouting_report: {
      ...result.scouting_report,
      summary_en: peak ? `Forecast through age 45 · Projected peak Impact ${impact.toFixed(1)}.`
        : 'No future NBA seasons projected beyond age 45.',
      summary_zh: peak ? `预测至45岁 · 预计巅峰影响力 ${impact.toFixed(1)}。`
        : '不预测45岁之后的 NBA 赛季。',
    },
  };
}
