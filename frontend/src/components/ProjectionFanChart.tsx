import { useMemo, useState } from 'react';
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
}

export function ProjectionFanChart({
  projection,
  overlayComp = null,
  whatIfProjection = null,
  selectedMetric,
  onMetricChange,
}: ProjectionFanChartProps) {
  const { t } = useLang();
  const { labels } = useForecast();
  const [localMetric, setLocalMetric] = useState('impact_score');
  const metric = selectedMetric ?? localMetric;
  const setMetric = onMetricChange ?? setLocalMetric;
  const meta = METRICS.find((m) => m.key === metric) || METRICS[0];

  const chartData = useMemo(() => {
    const hist = projection.history.map((p) => {
      const m = p.metrics[metric];
      return {
        label: `${p.season_label} (${p.age})`,
        shortLabel: `'${String(p.season).slice(-2)}`,
        seasonLabel: p.season_label,
        band: m,
        survival: p.survival_rate,
        age: p.age,
        actual: m?.median ?? null,
        median: p.season === projection.current_season ? m?.median ?? null : null,
        bandBase: null as number | null,
        bandRange: null as number | null,
        floor: m?.floor ?? null,
        ceiling: m?.ceiling ?? null,
        compVal: p.season === projection.current_season && overlayComp ? overlayComp.base_stats[metric] ?? null : null,
        whatIfVal: p.season === projection.current_season && whatIfProjection ? m?.median ?? null : null,
      };
    });

    const proj = projection.projection.map((p, idx) => {
      const m = p.metrics[metric];
      const flr = m?.floor ?? 0;
      const ceil = m?.ceiling ?? 0;
      const compPt = overlayComp?.trajectory?.find((tr) => tr.year_offset === idx + 1);
      const wiPt = whatIfProjection?.projection?.[idx]?.metrics?.[metric];
      return {
        label: `${p.season_label} (${p.age})`,
        shortLabel: `'${String(p.season).slice(-2)}`,
        seasonLabel: p.season_label,
        band: m,
        survival: p.survival_rate,
        age: p.age,
        actual: null,
        median: m?.median ?? null,
        bandBase: flr,
        bandRange: Math.max(0, ceil - flr),
        floor: flr,
        ceiling: ceil,
        compVal: compPt ? compPt[metric] ?? null : null,
        whatIfVal: wiPt ? wiPt.median ?? null : null,
      };
    });

    return [...hist, ...proj];
  }, [projection, metric, overlayComp, whatIfProjection]);

  const splitLabel = `'${String(projection.current_season).slice(-2)}`;

  return (
    <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-4 sm:p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-bold text-white">
            {t('10-Year Career Development Fan (Floor / Median / Ceiling)', '未来 10 年发展预测区间（下限 / 中位 / 上限）')}
            <InfoTip term="comps" />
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
                {t(`Overlay: ${overlayComp.full_name} (from age ${overlayComp.comp_age})`, `对比曲线：${overlayComp.full_name}（${overlayComp.comp_age}岁起）`)}
              </Explanation>
            )}
          </p>
        </div>

        <div className="flex flex-wrap gap-1">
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
      {!projection.web_approximation && <ModelMix projection={projection} metric={metric} />}

      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-400">
        <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-slate-200" />{projection.web_approximation ? t('Translated rookie baseline', '换算新秀基准') : t('Actual', '实际')}</span>
        <span className="inline-flex items-center gap-1.5"><span className="w-4 h-2 rounded-sm bg-amber-500/30 border border-amber-500/70" />{projection.web_approximation ? t('Estimated range', '估计范围') : t('10th–90th percentile', '第10–90百分位')}</span>
        <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-dashed border-amber-400" />{t('Projected median', '预测中位')}</span>
        {overlayComp && <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-cyan-400" />{overlayComp.full_name}</span>}
        {whatIfProjection && <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-dashed border-emerald-400" />{t('What-If median', '假设进化中位')}</span>}
        {metric === 'bpg' && <InfoTip term="bpg" />}
        {metric === 'impact_score' && <InfoTip term="impact_score" />}
        {metric === 'ts_pct' && <InfoTip term="ts_pct" />}
      </div>
      <div className="w-full h-[310px]">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={chartData} margin={{ top: 10, right: 16, left: -4, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--lab-chart-grid)" />
            <XAxis dataKey="shortLabel" tick={{ fill: 'var(--lab-chart-axis)', fontSize: 11 }} stroke="var(--lab-chart-grid)" />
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
                if (row.actual != null) extra.push({ label: t('Actual', '实际'), value: meta.fmt(row.actual), color: '#e2e8f0' });
                if (row.compVal != null) extra.push({ label: overlayComp?.full_name || t('Comp', '相似球员'), value: meta.fmt(row.compVal), color: '#38bdf8' });
                if (row.whatIfVal != null) extra.push({ label: t('What-If median', '假设进化中位'), value: meta.fmt(row.whatIfVal), color: '#10b981' });
                return (
                  <ChartTooltipCard title={row.seasonLabel} subtitle={t(`Age ${row.age} · ${meta.en}`, `${row.age} 岁 · ${meta.zh}`)}>
                    {row.actual == null && row.band && <ProjectionBandDetails band={row.band} survival={row.survival} format={meta.fmt} />}
                    {extra.length > 0 && <TooltipValues rows={extra} />}
                  </ChartTooltipCard>
                );
              }}
            />
            <ReferenceLine x={splitLabel} stroke="var(--lab-chart-axis)" strokeDasharray="4 4" />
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
