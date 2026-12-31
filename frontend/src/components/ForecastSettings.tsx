import { Explanation } from './InfoTip';
import { createContext, useContext, useState, type ReactNode } from 'react';
import { useLang } from '../i18n/LanguageContext';
import type { ComponentModel, Contribution, ForecastModel, ProjectionResponse } from '../types';

const storageKey = 'nba_lab_forecast';
export const components: ComponentModel[] = ['omnicourt', 'boosting', 'ridge', 'comps', 'aging'];
const choices: ForecastModel[] = import.meta.env.MODE === 'pages' ? ['legacy', 'adaptive'] : ['legacy', 'adaptive', ...components];
const colors = ['#fbbf24', '#a5b4fc', '#c4b5fd', '#22d3ee', '#34d399'];
const ForecastContext = createContext<{ model: ForecastModel; select: (model: ForecastModel) => void } | null>(null);

export function ForecastProvider({ children }: { children: ReactNode }) {
  const [model, setModel] = useState<ForecastModel>(() => {
    try {
      const saved = localStorage.getItem(storageKey);
      return choices.find((key) => key === saved) ?? 'adaptive';
    } catch { return 'adaptive'; }
  });
  function select(next: ForecastModel) {
    if (!choices.includes(next)) return;
    setModel(next);
    try { localStorage.setItem(storageKey, next); } catch {}
  }
  return <ForecastContext.Provider value={{ model, select }}>{children}</ForecastContext.Provider>;
}

export function useForecast() {
  const { t } = useLang();
  const state = useContext(ForecastContext);
  if (!state) throw new Error('Missing ForecastProvider');
  const labels = {
    legacy: t('Legacy Hybrid', '经典混合模型'),
    adaptive: t('Combined · Adaptive Ensemble', '综合 · 自适应集成'),
    tiered: t('Adaptive · tier-adjusted', '自适应 · 分级调整'),
    omnicourt: t('HoopAtlas Omni', 'HoopAtlas Omni 全场模型'),
    boosting: t('Gradient boosting', '梯度提升'),
    ridge: t('Ridge regression', '岭回归'),
    comps: t('Historical peers', '历史相似球员'),
    aging: t('Age curves', '年龄曲线'),
    persistence: t('No change', '保持不变'),
  };
  return { ...state, labels };
}

export function ModelPicker() {
  const { t } = useLang();
  const { model, select, labels } = useForecast();
  return (
    <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-slate-300">
      <label className="flex flex-wrap items-center gap-2 min-w-0">
        {t('Forecast model', '预测模型')}
        <select className="model-select min-w-0 flex-auto" value={model}
          onChange={(event) => select(event.target.value as ForecastModel)}>
          <option value="adaptive">{labels.adaptive}</option>
          <option value="legacy">{labels.legacy}</option>
          {choices.length > 2 && <optgroup label={t('Individual models', '独立模型')}>
            {components.map((key) => <option key={key} value={key}>{labels[key]}</option>)}
          </optgroup>}
        </select>
      </label>
      <Explanation label={t('Combined forecast', '综合预测')}>
        {t('The combined model blends HoopAtlas Omni, base-stat gradient boosting, Ridge, historical peers and age curves. Weights vary by statistic, forecast year and data coverage; unsupported components can receive zero weight. Legacy Hybrid remains available as a separate baseline.', '综合模型融合 HoopAtlas Omni 全场模型、基础数据梯度提升、岭回归、历史相似球员及年龄曲线。权重随统计指标、预测年份和数据覆盖变化；缺乏有效数据的模型可获得零权重。经典混合模型可作为独立基准。')}
      </Explanation>
    </div>
  );
}

export function Weights({ data }: { data: Contribution }) {
  const { t } = useLang();
  const { labels } = useForecast();
  return (
    <div className="space-y-2 min-w-0">
      <div className="flex rounded-full overflow-hidden h-1.5 bg-slate-800" aria-hidden="true">
        {components.map((key, index) => <span key={key} className="weight-segment"
          style={{ background: colors[index], width: (data.weights[key] * 100) + '%' }} />)}
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1.5 text-xs tabular-nums text-slate-300">
        {components.map((key, index) => data.weights[key] > 0.00001 && (
          <span className="flex gap-1.5 items-center" key={key}>
            <span className="h-2 w-2 rounded-full" style={{ background: colors[index] }} />
            {labels[key]} <b>{(data.weights[key] * 100).toFixed(1)}%</b>
          </span>
        ))}
        <span className="text-slate-400">{t('Calibration', '校准样本')} · {data.n} / {data.pool_n}
          {data.n < 80 && t(' · pooled', ' · 合并样本')}</span>
      </div>
    </div>
  );
}

export function ModelMix({ projection, metric }: { projection: ProjectionResponse; metric: string }) {
  const { t } = useLang();
  const [offset, setOffset] = useState(0);
  const [survival, setSurvival] = useState(false);
  const rim = metric === 'bpg' ? projection.rim_protection : undefined;
  const data = projection.contributions?.[offset]?.[survival ? 'survival' : metric];
  if (!data && projection.forecast_model === 'legacy' && projection.nba_tier) {
    const mix = projection.model_blend;
    return (
      <details className="rounded-xl bg-slate-950/35 border border-slate-700/60 px-3 py-2.5 text-xs">
        <summary className="cursor-pointer font-semibold text-slate-200">{t('Model weights', '模型权重')}</summary>
        {rim && <p className="mt-2 text-cyan-300">{t('Year 1 · Own blocks per 36 × projected minutes ÷ 36', '第 1 年 · 每 36 分钟盖帽 × 预计出场时间 ÷ 36')} · {rim.blocks_per_36.toFixed(2)} BLK/36 · {(rim.shares[0] * 100).toFixed(1)}%</p>}
        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 tabular-nums text-slate-300">
          <span>{t('Year 1 · Impact & PPG', '第 1 年 · 影响力与得分')}</span>
          <span>{t('ML ensemble', '机器学习集成')} <b>{(mix.ml_weight * 100).toFixed(1)}%</b></span>
          <span>{t('Historical peers', '历史相似球员')} <b>{(mix.comp_weight * 100).toFixed(1)}%</b></span>
          <span className="text-emerald-300">{t('Age curve', '年龄曲线')} <b>{((mix.aging_weight ?? 0) * 100).toFixed(1)}%</b></span>
        </div>
      </details>
    );
  }
  if (!data) return null;
  return (
    <details className="rounded-xl bg-slate-950/35 border border-slate-700/60 px-3 py-2.5 text-xs">
      <summary className="cursor-pointer font-semibold text-slate-200">{t('Model weights & calibration', '模型权重与校准')}
        <span className="ml-2 font-normal text-slate-400">{projection.forecast_model === 'adaptive'
          ? t('Combined · 5 components', '综合 · 5 个子模型')
          : t('Experimental · trained through 2025–26', '实验模型 · 训练截至 2025–26 赛季')}</span>
      </summary>
      <div className="flex flex-wrap items-center gap-3 my-3">
        <select className="model-select" value={offset} onChange={(event) => setOffset(Number(event.target.value))}
          aria-label={t('Forecast year', '预测年份')}>
          {projection.projection.map((point, index) => <option value={index} key={point.season}>{point.season_label}</option>)}
        </select>
        <label className="flex gap-1.5 items-center"><input type="checkbox" checked={survival}
          onChange={(event) => setSurvival(event.target.checked)} />{t('Survival instead of selected metric', '查看留存率权重')}</label>
      </div>
      {rim && !survival && (
        <p className="mb-2 text-cyan-300">{t('Own block rate × projected minutes', '个人盖帽率 × 预计出场时间')} · {rim.blocks_per_36.toFixed(2)} BLK/36 · {(rim.shares[offset] * 100).toFixed(1)}%
          {' · '}{t('Remaining model mix below', '下方为剩余部分的模型配比')}</p>
      )}
      <Weights data={data} />
      {projection.forecast_model === 'adaptive' && projection.nba_tier && !survival && ['impact_score', 'ppg'].includes(metric) && (
        <p className="mt-2 tabular-nums text-emerald-300">{t('Tier adjustment toward age curve', '分级调整：向年龄曲线靠拢')} · {((projection.nba_tier.development_weight ?? 0) * 100).toFixed(1)}%</p>
      )}
      <Explanation label={t('Calibration', '校准样本')} className="block mt-2 text-slate-400 leading-relaxed">
        {t('Bands use the 10th and 90th percentiles of holdout errors. Stats assume at least 10 games; survival is the chance of reaching that mark. All research modes share HoopAtlas Omni’s five-year tier estimates.',
          '区间取样本外误差的第 10 和 90 百分位。统计值以至少出场 10 次为条件，留存率为达到该门槛的概率。实验模型共用 HoopAtlas Omni 五年巅峰等级估计。')}
        {projection.forecast_model === 'comps' && t(' When fewer than four peers qualify, HoopAtlas Omni fills in.', ' 有效相似球员不足四名时使用 HoopAtlas Omni。')}
      </Explanation>
    </details>
  );
}
