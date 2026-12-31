import { useState } from 'react';
import { CheckCircle2, FlaskConical, History, RefreshCw } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { SummaryStats } from '../types';
import { api } from '../api/client';
import { useLang } from '../i18n/LanguageContext';
import { ChartTooltipCard, SeriesTooltip, TooltipValues } from '../components/ChartTooltip';
import { TableScroll } from '../components/TableScroll';
import { ResearchLab } from '../components/ResearchLab';
import { CareerReplayPanel } from '../components/CareerReplayPanel';
import type { ReviewHandler } from '../components/AgentReviewButton';

interface ModelLabPageProps {
  summary: SummaryStats | null;
  onRefreshDone: () => void;
  onReview?: ReviewHandler;
}

const LITERATURE_MODELS = [
  {
    name: 'FiveThirtyEight CARMELO / RAPTOR',
    method_en: 'Similarity-weighted aging curves + probabilistic tier outcomes',
    method_zh: '历史相似球员加权老化曲线 + 职业层级概率分布',
    status_en: 'Datasets archived; live engine retired',
    status_zh: '历史数据开源；实时引擎已停更',
  },
  {
    name: 'DARKO (Daily Plus-Minus)',
    method_en: 'Exponential-decay Kalman filter + position aging curves',
    method_zh: '指数衰减卡尔曼滤波 + 分位置老化曲线',
    status_en: 'Methodology public; live app proprietary',
    status_zh: '方法论公开；生产系统闭源',
  },
  {
    name: 'Kevin Pelton SCHOENE / WARP',
    method_en: 'Historical comps + NCAA/Int’l → NBA league translation multipliers',
    method_zh: '历史模板 + NCAA/国际联赛 → NBA 统计换算系数',
    status_en: 'Formula published; proprietary ESPN tool',
    status_zh: '公式公开；内部工具闭源',
  },
  {
    name: 'shoeb0x/nba_draft (GitHub)',
    method_en: 'LightGBM + Ridge predicting 5-yr Peak BPM/RAPM from NCAA + Combine',
    method_zh: 'LightGBM + Ridge 预测 NCAA+体测球员5年巅峰 BPM',
    status_en: 'Open-source scripts (NCAA only, no UI)',
    status_zh: '开源研究脚本（仅限NCAA，无UI）',
  },
  {
    name: 'HoopAtlas Hybrid Engine (Ours)',
    method_en: 'HistGBR + Ridge ML (60%) + CARMELO Comps (40%) + HS/NCAA/Int’l Translator + 100Q DNA',
    method_zh: 'HistGBR+Ridge 集成(60%) + 相似轨迹(40%) + 高中/NCAA换算 + 100题战术DNA',
    status_en: 'Live locally on 2000–2027 ESPN NBA data',
    status_zh: '本地运行 · 实时接入 2000–2027 数据',
    highlight: true,
  },
];

export function ModelLabPage({ summary, onRefreshDone, onReview }: ModelLabPageProps) {
  const { t } = useLang();
  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState('');

  const handleSync = async () => {
    setSyncing(true);
    setSyncMsg('');
    try {
      const res = await api.refreshCurrentSeason();
      setSyncMsg(
        t(
          `Synced ${res.summary.rows_fetched} live 2026–27 player rows successfully.`,
          `成功同步 ${res.summary.rows_fetched} 条 2026–27 实时球员数据。`
        )
      );
      onRefreshDone();
    } catch (e) {
      setSyncMsg(String(e));
    } finally {
      setSyncing(false);
    }
  };

  const mm = summary?.model_metrics || {};
  const horizons = mm.horizons || {};
  const clf = mm.tier_classifier || {};

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-black text-white flex items-center gap-2">
            <FlaskConical className="w-5 h-5 text-amber-400" />
            {t('Model Research, Backtest & Live Data Sync', '模型研究、回测精度与实时数据同步')}
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            {t(
              `Legacy ML split: ${mm.val_split || 'Train <= 2021, Validate 2022–2026'} · Last sync: ${summary?.last_sync_utc || '—'}`,
              `经典模型训练至 2021 年，验证 2022–2026 年 · 最近同步：${summary?.last_sync_utc || '—'}`
            )}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <a href="#career-replay" className="flex items-center gap-2 rounded-xl border border-cyan-400/30 bg-cyan-400/10 px-4 py-2 text-xs font-bold text-cyan-300 hover:bg-cyan-400/20">
            <History size={14} />{t('Career Replay', '职业生涯重演')}
          </a>
          {import.meta.env.MODE !== 'pages' && <button
            onClick={handleSync}
            disabled={syncing}
            className="flex items-center gap-2 px-4 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${syncing ? 'animate-spin' : ''}`} />
            <span>{syncing ? t('Syncing 2026–27...', '正在同步 2026–27...') : t('Sync Live 2026–27 Stats', '一键同步最新 2026–27 数据')}</span>
          </button>}
        </div>
      </div>

      {syncMsg && (
        <div className="rounded-xl border border-emerald-500/35 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" />
          <span>{syncMsg}</span>
        </div>
      )}

      <ResearchLab />
      <CareerReplayPanel onReview={onReview} />
      {/* Existing Models Comparison */}
      <div className="rounded-2xl border border-slate-800 bg-[#0c1322] overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 text-xs font-bold uppercase tracking-wider text-slate-400">
          {t('Research references · External models are not connected', '模型文献对比 · 未接入外部模型')}
        </div>
        <TableScroll label={t('Research model comparison', '研究模型对比')}>
          <table className="w-full min-w-[720px] text-sm">
            <thead className="bg-slate-900/70 text-[11px] uppercase text-slate-400">
              <tr>
                <th className="text-left px-4 py-2.5">{t('Model / Project', '模型 / 项目')}</th>
                <th className="text-left px-4 py-2.5">{t('Methodology', '核心方法论')}</th>
                <th className="text-left px-4 py-2.5">{t('Availability', '可用性')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {LITERATURE_MODELS.map((m) => (
                <tr key={m.name} className={m.highlight ? 'bg-amber-500/10' : 'hover:bg-slate-800/35'}>
                  <td className={`px-4 py-3 font-bold ${m.highlight ? 'text-amber-300' : 'text-white'}`}>{m.name}</td>
                  <td className="px-4 py-3 text-xs text-slate-300">{t(m.method_en, m.method_zh)}</td>
                  <td className="px-4 py-3 text-xs text-slate-400">{t(m.status_en, m.status_zh)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>
      </div>

      {/* Holdout Validation Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 rounded-2xl border border-slate-800 bg-[#0c1322] overflow-hidden">
          <div className="px-5 py-3 border-b border-slate-800 text-xs font-bold uppercase tracking-wider text-slate-400">
            {t('2022–2026 Holdout Backtest vs. Naive Persistence Baseline', '2022–2026 样本外回测 vs. 朴素基线')}
          </div>
          <TableScroll label={t('Holdout backtest metrics', '样本外回测指标')}>
            <table className="w-full min-w-[660px] text-xs tabular-nums">
              <thead className="bg-slate-900/70 text-slate-400">
                <tr>
                  <th className="px-4 py-2 text-left">{t('Horizon', '预测跨度')}</th>
                  <th className="px-3 py-2 text-right">Val N</th>
                  <th className="px-3 py-2 text-right">Impact MAE</th>
                  <th className="px-3 py-2 text-right">Naive MAE</th>
                  <th className="px-3 py-2 text-right">R²</th>
                  <th className="px-3 py-2 text-right">PPG MAE</th>
                  <th className="px-3 py-2 text-right">PPG Gain</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/50">
                {Object.entries(horizons).map(([hk, hv]: [string, any]) => {
                  const imp = hv.targets?.impact_score || {};
                  const ppg = hv.targets?.ppg || {};
                  return (
                    <tr key={hk} className="hover:bg-slate-800/35">
                      <td className="px-4 py-2.5 font-mono font-bold text-amber-300">+{hk.slice(1)} {t('yr', '年')}</td>
                      <td className="px-3 py-2.5 text-right text-slate-400">{hv.val_n}</td>
                      <td className="px-3 py-2.5 text-right font-bold text-white">{imp.mae?.toFixed(3)}</td>
                      <td className="px-3 py-2.5 text-right text-slate-400">{imp.naive_mae?.toFixed(3)}</td>
                      <td className="px-3 py-2.5 text-right text-cyan-300">{imp.r2?.toFixed(3)}</td>
                      <td className="px-3 py-2.5 text-right font-bold text-white">{ppg.mae?.toFixed(2)}</td>
                      <td className="px-3 py-2.5 text-right text-emerald-400 font-bold">
                        {ppg.improvement_pct > 0 ? `+${ppg.improvement_pct}%` : `${ppg.improvement_pct}%`}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </TableScroll>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-5 space-y-4">
          <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
            {t('Career Peak Tier Classifier', '5年巅峰层级分类器')}
          </div>
          <div className="space-y-3">
            <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
              <div className="text-[11px] text-slate-400">{t('Exact Tier Accuracy', '精准命中率')}</div>
              <div className="text-2xl font-black text-cyan-300 tabular-nums">
                {clf.exact_accuracy ? `${(clf.exact_accuracy * 100).toFixed(1)}%` : '—'}
              </div>
            </div>
            <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
              <div className="text-[11px] text-slate-400">{t('Within ±1 Tier Accuracy', '误差 ±1 档准确率')}</div>
              <div className="text-2xl font-black text-emerald-400 tabular-nums">
                {clf.within_one_tier_accuracy ? `${(clf.within_one_tier_accuracy * 100).toFixed(1)}%` : '—'}
              </div>
            </div>
            <div className="text-xs text-slate-400">
              {t(`Similarity Index Size: ${mm.sim_index_size || '—'} historical seasons`, `历史相似检索库规模：${mm.sim_index_size || '—'} 个赛季样本`)}
            </div>
          </div>
        </div>
      </div>

      {/* Holdout Predicted vs Actual Scatter & Permutation Feature Importances */}
      {(mm.val_scatter?.length > 0 || mm.feature_importances?.length > 0) && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {mm.val_scatter?.length > 0 && (
            <div className="lg:col-span-7 rounded-2xl border border-slate-800 bg-[#0c1322] p-5 space-y-2">
              <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
                {t('2022–2026 Holdout: Predicted vs. Actual PPG (+1 yr)', '2022–2026 样本外回测：预测得分 vs. 实际得分 (+1年)')}
              </div>
              <div className="w-full h-[270px]">
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart margin={{ top: 10, right: 16, left: -8, bottom: 8 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--lab-chart-grid)" />
                    <XAxis
                      type="number"
                      dataKey="pred_ppg"
                      name={t('Predicted PPG', '预测得分')}
                      domain={[0, 35]}
                      tick={{ fill: 'var(--lab-chart-axis)', fontSize: 11 }}
                      stroke="var(--lab-chart-grid)"
                    />
                    <YAxis
                      type="number"
                      dataKey="actual_ppg"
                      name={t('Actual PPG', '实际得分')}
                      domain={[0, 35]}
                      tick={{ fill: 'var(--lab-chart-axis)', fontSize: 11 }}
                      stroke="var(--lab-chart-grid)"
                    />
                    <ReferenceLine segment={[{ x: 0, y: 0 }, { x: 35, y: 35 }]} stroke="#f59e0b" strokeDasharray="4 4" />
                    <Tooltip
                      cursor={{ strokeDasharray: '3 3' }}
                      content={({ active, payload }) => {
                        if (!active || !payload?.length) return null;
                        const point = payload[0].payload;
                        return (
                          <ChartTooltipCard title={point.name} subtitle={t(`Season ${point.season} · Holdout`, `${point.season} 赛季 · 样本外`)}>
                            <TooltipValues rows={[
                              { label: t('Predicted PPG', '预测得分'), value: point.pred_ppg.toFixed(1), color: '#38bdf8' },
                              { label: t('Actual PPG', '实际得分'), value: point.actual_ppg.toFixed(1) },
                              { label: t('Prediction error', '预测误差'), value: (point.pred_ppg - point.actual_ppg).toFixed(1), color: '#f59e0b' },
                            ]} />
                          </ChartTooltipCard>
                        );
                      }}
                    />
                    <Scatter data={mm.val_scatter} fill="#38bdf8" fillOpacity={0.65} animationDuration={450} />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {mm.feature_importances?.length > 0 && (
            <div className="lg:col-span-5 rounded-2xl border border-slate-800 bg-[#0c1322] p-5 space-y-2">
              <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
                {t('Top Predictive Features (Permutation Importance)', '核心预测特征权重（置换重要性）')}
              </div>
              <div className="w-full h-[270px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={mm.feature_importances.slice(0, 8).map((f: any) => ({
                      label: t(f.label_en, f.label_zh),
                      importance: f.importance,
                    }))}
                    layout="vertical"
                    margin={{ top: 4, right: 16, left: 10, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--lab-chart-grid)" horizontal={false} />
                    <XAxis type="number" tick={{ fill: 'var(--lab-chart-axis)', fontSize: 10 }} stroke="var(--lab-chart-grid)" />
                    <YAxis type="category" dataKey="label" width={115} tick={{ fill: 'var(--lab-chart-axis)', fontSize: 10.5 }} stroke="var(--lab-chart-grid)" />
                    <Tooltip content={(props) => <SeriesTooltip {...props} precision={3} />} />
                    <Bar dataKey="importance" name={t('Permutation importance', '置换重要性')} fill="#f59e0b" radius={[0, 6, 6, 0]} animationDuration={450} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
