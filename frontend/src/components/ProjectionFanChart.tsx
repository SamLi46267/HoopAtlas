import { useEffect, useMemo, useState } from 'react';
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { HistoricalComp, ProjectionResponse } from '../types';
import { useLang } from '../i18n/LanguageContext';
import { ChartTooltipCard, ProjectionBandDetails, TooltipValues } from './ChartTooltip';
import { Explanation, InfoTip } from './InfoTip';
import { ModelMix, useForecast } from './ForecastSettings';
import { actualPoints, alignedComp, careerAlignment, careerPoints, forecastPoints, type CareerSeason } from '../api/careerHistory';
import { api } from '../api/client';
import { CareerToggle } from './CareerToggle';

const METRICS = [
  { key: 'impact_score', en: 'Impact Score', zh: '综合影响力', fmt: (v: number) => `${v >= 0 ? '+' : ''}${v.toFixed(1)}` },
  { key: 'ppg', en: 'PPG', zh: '场均得分', fmt: (v: number) => v.toFixed(1) },
  { key: 'rpg', en: 'RPG', zh: '场均篮板', fmt: (v: number) => v.toFixed(1) },
  { key: 'apg', en: 'APG', zh: '场均助攻', fmt: (v: number) => v.toFixed(1) },
  { key: 'spg', en: 'SPG', zh: '场均抢断', fmt: (v: number) => v.toFixed(2) },
  { key: 'bpg', en: 'BPG', zh: '场均盖帽', fmt: (v: number) => v.toFixed(2) },
  { key: 'ts_pct', en: 'TS%', zh: '真实命中率', fmt: (v: number) => `${(v * 100).toFixed(1)}%` },
  { key: 'mpg', en: 'MPG', zh: '场均时间', fmt: (v: number) => v.toFixed(1) },
];

interface ProjectionFanChartProps {
  projection: ProjectionResponse;
  overlayComp?: HistoricalComp | null;
  whatIfProjection?: ProjectionResponse | null;
  selectedMetric?: string;
  onMetricChange?: (metric: string) => void;
  career?: CareerSeason[];
  showCareer: boolean;
  onCareerChange: (value: boolean) => void;
  prospect?: boolean;
}

export function ProjectionFanChart({
  projection,
  overlayComp = null,
  whatIfProjection = null,
  selectedMetric,
  onMetricChange,
  career,
  showCareer,
  onCareerChange,
  prospect = false,
}: ProjectionFanChartProps) {
  const { t } = useLang();
  const { labels } = useForecast();
  const [localMetric, setLocalMetric] = useState('impact_score');
  const metric = selectedMetric ?? localMetric;
  const setMetric = onMetricChange ?? setLocalMetric;
  const meta = METRICS.find((m) => m.key === metric) || METRICS[0];
  const compId = overlayComp?.player_id;
  const [compCareer, setCompCareer] = useState<{ id: string; rows: CareerSeason[] } | null>(null);
  useEffect(() => {
    if (!showCareer || !compId) return;
    let active = true;
    api.getCareer(compId)
      .then(rows => { if (active) setCompCareer({ id: compId, rows }); })
      .catch(() => { if (active) setCompCareer({ id: compId, rows: [] }); });
    return () => { active = false; };
  }, [showCareer, compId]);

  const chartData = useMemo(() => {
    const observed = showCareer ? actualPoints(projection, career) : projection.history;
    const careerKey = careerAlignment(observed, projection.current_season);
    const key = (point: (typeof observed)[number]) => showCareer ? careerKey(point) : point.season;
    const actual = new Map(observed.map(point => [key(point), point]));
    const forecasts = new Map(forecastPoints(projection, observed).map(point => [key(point), point]));
    const compRows = showCareer && compCareer && compCareer.id === compId ? compCareer.rows : [];
    const matchSeason = overlayComp?.comp_season;
    const compPoints = careerPoints(compRows);
    const comp = showCareer
      ? new Map(compPoints.flatMap((point, index) => point.metrics[metric] ? [[index + 1, point.metrics[metric].median] as const] : []))
      : overlayComp ? alignedComp(overlayComp, projection.current_season, metric, []) : new Map<number, number>();
    const whatIf = new Map(whatIfProjection?.projection.map(point => [key(point), point.metrics[metric]?.median]));
    const anchor = showCareer ? careerKey({ season: projection.current_season, is_projected: false }) : projection.current_season;
    const years = new Set([...actual.keys(), ...forecasts.keys()]);
    if (showCareer) for (const year of comp.keys()) years.add(year);
    return [...years].sort((a, b) => a - b).map(x => {
      const observedPoint = actual.get(x);
      const forecastPoint = forecasts.get(x);
      const season = observedPoint?.season ?? forecastPoint?.season ?? x;
      const m = forecastPoint?.metrics[metric];
      const future = forecastPoint?.is_projected === true;
      const hasComp = comp.has(x);
      const compPoint = showCareer ? compPoints[x - 1] : undefined;
      const matchedYear = showCareer ? compPoint?.season : matchSeason == null ? null : matchSeason + x - projection.current_season;
      return {
        x,
        anchor,
        season,
        seasonLabel: observedPoint?.season_label ?? forecastPoint?.season_label ?? null,
        forecastSeason: forecastPoint?.is_projected ? forecastPoint.season_label : null,
        band: future ? m : undefined,
        survival: forecastPoint?.survival_rate ?? 100,
        age: observedPoint?.age ?? forecastPoint?.age,
        actual: observedPoint?.metrics[metric]?.median ?? null,
        median: m?.median ?? null,
        bandBase: future ? m?.floor ?? null : null,
        bandRange: future && m ? Math.max(0, m.ceiling - m.floor) : null,
        floor: m?.floor ?? null,
        ceiling: m?.ceiling ?? null,
        compVal: hasComp ? comp.get(x) : null,
        compSeason: hasComp && matchedYear != null ? `${matchedYear - 1}-${String(matchedYear).slice(-2)}` : null,
        compAge: compPoint?.age ?? (overlayComp && matchedYear != null ? overlayComp.comp_age + matchedYear - overlayComp.comp_season : null),
        whatIfVal: whatIf.get(x) ?? (whatIfProjection && x === anchor ? observedPoint?.metrics[metric]?.median ?? null : null),
      };
    });
  }, [projection, metric, overlayComp, whatIfProjection, career, showCareer, compCareer, compId]);

  return (
    <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-4 sm:p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-bold text-white">
            {showCareer ? t('Career history & forecast', '完整生涯与预测') : t('Career Development Fan (Floor / Median / Ceiling)', '生涯发展预测区间（下限 / 中位 / 上限）')}
            <InfoTip term="comps" />
            <InfoTip term="forecast_age" />
            {projection.projection.length < 10 && <span className="ml-2 text-xs text-amber-300">{t('Age 45 cap', '45岁上限')}</span>}
          </h3>
          <p className="text-xs text-slate-400">
            {projection.fallback && <span className="text-amber-300">{t('Model unavailable · Using Legacy Hybrid. ', '模型不可用 · 已切换到经典混合模型。')}</span>}
            {projection.web_approximation ? (
              <span className="text-amber-300 font-semibold">{labels[projection.forecast_model ?? 'legacy']} · {t('Browser estimate', '浏览器近似预测')}</span>
            ) : projection.contributions ? (
              <span className="text-amber-300 font-semibold">
                {labels[projection.forecast_model ?? 'legacy']} · {projection.depth === 'tracking'
                  ? t('Tracking', '追踪数据') : projection.depth === 'shots' ? t('Shot data', '投篮数据') : t('Box score', '基础统计')}
                {projection.current_season < 2026 && t(' · Retrospective scenario, not an as-of forecast', ' · 历史情景模拟，非当年实时预测')}
              </span>
            ) : <><span className="text-amber-300 font-semibold">{labels.legacy}</span>{!projection.nba_tier && <Explanation label={t('Model weights', '模型权重')} className="ml-2">{t(
              `Blend: ${Math.round(projection.model_blend.ml_weight * 100)}% ML Ensemble + ${Math.round(projection.model_blend.comp_weight * 100)}% Historical Comps`,
              `模型融合：${Math.round(projection.model_blend.ml_weight * 100)}% 机器学习集成 + ${Math.round(projection.model_blend.comp_weight * 100)}% 历史相似轨迹`
            )}</Explanation>}</>}
            {overlayComp && (
              <Explanation label={t('Career overlay', '生涯对比')} className="ml-2 text-cyan-300 font-semibold">
                {showCareer ? t(`Overlay: ${overlayComp.full_name} (by career season)`, `对比曲线：${overlayComp.full_name}（按生涯赛季）`)
                  : t(`Overlay: ${overlayComp.full_name} (from age ${overlayComp.comp_age})`, `对比曲线：${overlayComp.full_name}（${overlayComp.comp_age}岁起）`)}
              </Explanation>
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1">
          <CareerToggle value={showCareer} onChange={onCareerChange} />
          {METRICS.map((m) => (
            <button
              key={m.key}
              onClick={() => setMetric(m.key)}
              aria-pressed={metric === m.key}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-colors cursor-pointer ${
                metric === m.key
                  ? 'bg-amber-500 text-slate-950'
                  : 'bg-slate-800/80 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {t(m.en, m.zh)}
            </button>
          ))}
        </div>
      </div>
      {!projection.web_approximation && projection.projection.length > 0 && <ModelMix projection={projection} metric={metric} />}

      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-400">
        <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-slate-200" />{prospect ? t('Translated rookie baseline', '换算新秀基准') : t('Actual', '实际')}</span>
        <span className="inline-flex items-center gap-1.5"><span className="w-4 h-2 rounded-sm bg-amber-500/30 border border-amber-500/70" />{projection.web_approximation ? t('Estimated range', '估计范围') : t('10th–90th percentile', '第10–90百分位')}</span>
        <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-dashed border-amber-400" />{t('Projected median', '预测中位')}</span>
        {overlayComp && <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-cyan-400" />{overlayComp.full_name}</span>}
        {whatIfProjection && <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-dashed border-emerald-400" />{t('What-If median', '假设进化中位')}</span>}
        {metric === 'bpg' && <InfoTip term="bpg" />}
        {metric === 'impact_score' && <InfoTip term="impact_score" />}
        {metric === 'ts_pct' && <InfoTip term="ts_pct" />}
      </div>
      {showCareer && prospect && <p className="text-xs text-slate-400">{t('Custom prospects have no recorded NBA history. Select a comp to see an observed career.', '自定义新秀没有 NBA 实战历史。选择相似球员以查看实际生涯。')}</p>}
      {showCareer && overlayComp && <p role="status" className="text-xs text-cyan-300">
        {!compCareer || compCareer.id !== compId ? t('Loading comp career…', '正在加载相似球员生涯…')
          : compCareer.rows.length ? t('Season 1 vs. season 1, counting available career seasons. Hover for actual years and ages.', '按已有生涯赛季逐季对齐；悬停查看实际年份与年龄。')
            : t('Full comp history unavailable; switch to Forecast for the matched trajectory.', '暂无完整相似球员生涯；切换至预测查看匹配轨迹。')}
      </p>}
      <div className="w-full h-[310px]">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={chartData} margin={{ top: 10, right: 16, left: -4, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--lab-chart-grid)" />
            <XAxis dataKey="x" tickFormatter={year => showCareer ? t(`S${year}`, `第${year}季`) : `'${String(year).slice(-2)}`} tick={{ fill: 'var(--lab-chart-axis)', fontSize: 11 }} stroke="var(--lab-chart-grid)" />
            <YAxis
              tick={{ fill: 'var(--lab-chart-axis)', fontSize: 11 }}
              stroke="var(--lab-chart-grid)"
              tickFormatter={(v) => (metric === 'ts_pct' ? `${(v * 100).toFixed(0)}%` : String(Number(v).toFixed(metric === 'spg' || metric === 'bpg' ? 1 : 0)))}
            />
            <Tooltip
              content={({ active, payload }) => {
                if (!active || !payload?.length) return null;
                const row = payload[0].payload as (typeof chartData)[number];
                const extra = [];
                if (row.actual != null) extra.push({ label: prospect ? t('Translated baseline', '换算基准') : t('Actual', '实际'), value: meta.fmt(row.actual), color: '#e2e8f0' });
                if (row.compVal != null) extra.push({ label: `${overlayComp?.full_name || t('Comp', '相似球员')} · ${row.compSeason}`, value: meta.fmt(row.compVal) + (row.compAge != null ? t(` · Age ${row.compAge}`, ` · ${row.compAge} 岁`) : ''), color: '#38bdf8' });
                if (row.whatIfVal != null) extra.push({ label: t('What-If median', '假设进化中位'), value: meta.fmt(row.whatIfVal), color: '#10b981' });
                return (
                  <ChartTooltipCard title={showCareer ? t(`Career season ${row.x}`, `生涯第 ${row.x} 季`) : row.seasonLabel ?? t('Comparison season', '对比赛季')} subtitle={[showCareer ? row.seasonLabel : null, row.age == null ? null : t(`Age ${row.age}`, `${row.age} 岁`), t(meta.en, meta.zh)].filter(Boolean).join(' · ')}>
                    {row.forecastSeason && row.forecastSeason !== row.seasonLabel && <p className="text-xs text-slate-400">{t('Forecast', '预测')} · {row.forecastSeason}</p>}
                    {row.band && <ProjectionBandDetails band={row.band} survival={row.survival} format={meta.fmt} />}
                    {extra.length > 0 && <TooltipValues rows={extra} />}
                  </ChartTooltipCard>
                );
              }}
            />
            <ReferenceLine x={chartData[0]?.anchor ?? projection.current_season} stroke="var(--lab-chart-axis)" strokeDasharray="4 4" />
            {/* Shaded 10th-90th band via stacked transparent base + range */}
            <Area type="monotone" dataKey="bandBase" stackId="fan" stroke="none" fill="transparent" isAnimationActive={false} />
            <Area type="monotone" dataKey="bandRange" stackId="fan" stroke="none" fill="#f59e0b" fillOpacity={0.18} isAnimationActive={false} />
            {/* Historical actual line */}
            <Line type="monotone" dataKey="actual" stroke="#e2e8f0" strokeWidth={2.6} dot={{ r: 3.5, fill: '#e2e8f0' }} connectNulls isAnimationActive={false} />
            {/* Projected Median line */}
            <Line type="monotone" dataKey="median" stroke="#f59e0b" strokeWidth={2.8} strokeDasharray="5 3" dot={{ r: 3, fill: '#f59e0b' }} connectNulls isAnimationActive={false} />
            {/* Invisible tooltip anchor lines for ceiling / floor */}
            <Line type="monotone" dataKey="ceiling" stroke="#f59e0b" strokeOpacity={0.38} strokeWidth={1.1} dot={false} connectNulls isAnimationActive={false} />
            <Line type="monotone" dataKey="floor" stroke="#f59e0b" strokeOpacity={0.38} strokeWidth={1.1} dot={false} connectNulls isAnimationActive={false} />
            {/* Optional Historical Comp Overlay */}
            {overlayComp && (
              <Line
                type="monotone"
                dataKey="compVal"
                stroke="#38bdf8"
                strokeWidth={2.4}
                dot={{ r: 3, fill: '#38bdf8' }}
                connectNulls
                isAnimationActive={false}
              />
            )}
            {/* Optional What-If Counterfactual Curve */}
            {whatIfProjection && (
              <Line
                type="monotone"
                dataKey="whatIfVal"
                stroke="#10b981"
                strokeWidth={2.8}
                strokeDasharray="6 3"
                dot={{ r: 3.5, fill: '#10b981' }}
                connectNulls
                isAnimationActive={false}
              />
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
