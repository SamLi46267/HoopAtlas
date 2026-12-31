import { adjustments } from '../api/scenarios.json';
import { useEffect, useRef, useState } from 'react';
import { RotateCcw, Sliders, Sparkles } from 'lucide-react';
import { api } from '../api/client';
import type { ProjectionResponse } from '../types';
import { useLang } from '../i18n/LanguageContext';

interface WhatIfPanelProps {
  playerId: string;
  baseProjection: ProjectionResponse;
  whatIfProjection: ProjectionResponse | null;
  onResult: (proj: ProjectionResponse | null) => void;
}

const ZERO = {
  delta_fg3_pct: 0,
  delta_ts_pct: 0,
  delta_apg: 0,
  delta_tov: 0,
  delta_stocks: 0,
  delta_mpg: 0,
};

export function WhatIfPanel({
  playerId,
  baseProjection,
  whatIfProjection,
  onResult,
}: WhatIfPanelProps) {
  const { t } = useLang();
  const [adj, setAdj] = useState(ZERO);
  const [loading, setLoading] = useState(false);
  const request = useRef(0);
  useEffect(() => () => { request.current += 1; }, []);

  const runSim = async (nextAdj = adj) => {
    const sequence = ++request.current;
    setLoading(true);
    try {
      const res = await api.runWhatIf(playerId, nextAdj, baseProjection.forecast_model, !!baseProjection.nba_tier?.rookie);
      if (sequence === request.current) onResult(res);
    } catch (e) {
      console.error(e);
    } finally {
      if (sequence === request.current) setLoading(false);
    }
  };

  const applyPreset = (patch: Partial<typeof ZERO>) => {
    const merged = { ...ZERO, ...patch };
    setAdj(merged);
    runSim(merged);
  };

  const reset = () => {
    request.current += 1;
    setLoading(false);
    setAdj(ZERO);
    onResult(null);
  };

  const deltaPeak = whatIfProjection
    ? whatIfProjection.peak_impact_projected - baseProjection.peak_impact_projected
    : 0;

  return (
    <div className="rounded-2xl border border-emerald-500/35 bg-gradient-to-br from-emerald-500/10 via-[#0c1322] to-[#0a101d] p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Sliders className="w-4 h-4 text-emerald-400" />
            {t('Interactive "What-If" Development Simulator', '交互式“假设进化 (What-If)”发展模拟器')}
          </h3>
          <p className="inline-explanation text-xs text-slate-400">
            {t(
              'Adjust skill leaps below to overlay a live emerald counterfactual curve on the 10-year chart above.',
              '调整下方单项技术涨幅，实时在上方 10 年曲线中叠加翠绿色“假设进化”轨迹。'
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            onClick={() => applyPreset(adjustments[0])}
            className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 hover:border-emerald-400 text-[11px] font-semibold text-emerald-300 cursor-pointer"
          >
            {t('3PT Leap (+8%)', '三分质变 (+8%)')}
          </button>
          <button
            onClick={() => applyPreset(adjustments[1])}
            className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 hover:border-emerald-400 text-[11px] font-semibold text-cyan-300 cursor-pointer"
          >
            {t('Playmaking Leap', '组织进化 (+2.5 AST)')}
          </button>
          <button
            onClick={() => applyPreset(adjustments[2])}
            className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 hover:border-emerald-400 text-[11px] font-semibold text-amber-300 cursor-pointer"
          >
            {t('Two-Way Superstar', '攻防全能跃升')}
          </button>
          {whatIfProjection && (
            <button
              onClick={reset}
              className="px-2 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-300 flex items-center gap-1 cursor-pointer"
            >
              <RotateCcw className="w-3 h-3" /> {t('Reset', '重置')}
            </button>
          )}
        </div>
      </div>

      {import.meta.env.MODE !== 'pages' && <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {[
          { k: 'delta_fg3_pct', en: '3P% Improvement', zh: '三分命中率涨幅', min: -10, max: 15, step: 1, unit: '%' },
          { k: 'delta_ts_pct', en: 'TS% Efficiency Leap', zh: '真实命中率 (TS%) 涨幅', min: -8, max: 12, step: 0.5, unit: '%' },
          { k: 'delta_apg', en: 'Assists / Game (APG)', zh: '场均助攻增量', min: -3, max: 6, step: 0.5, unit: '' },
          { k: 'delta_tov', en: 'Turnovers (lower is better)', zh: '场均失误变化（负为更好）', min: -2, max: 2, step: 0.2, unit: '' },
          { k: 'delta_stocks', en: 'Defensive Stocks (STL+BLK)', zh: '抢断+盖帽增量', min: -1, max: 2.5, step: 0.2, unit: '' },
          { k: 'delta_mpg', en: 'Minutes Role Shift', zh: '出场时间变化', min: -8, max: 8, step: 1, unit: 'm' },
        ].map((sl) => {
          const val = (adj as any)[sl.k] as number;
          return (
            <div key={sl.k} className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">{t(sl.en, sl.zh)}</span>
                <span className={`font-mono font-bold tabular-nums ${val === 0 ? 'text-slate-500' : 'text-emerald-300'}`}>
                  {val > 0 ? `+${val}` : val}
                  {sl.unit}
                </span>
              </div>
              <input
                type="range"
                min={sl.min}
                max={sl.max}
                step={sl.step}
                value={val}
                onChange={(e) => setAdj((prev) => ({ ...prev, [sl.k]: Number(e.target.value) }))}
                className="w-full accent-emerald-400 cursor-pointer"
              />
            </div>
          );
        })}
      </div>}

      <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-800/80">
        {import.meta.env.MODE !== 'pages' && <button
          onClick={() => runSim(adj)}
          disabled={loading}
          className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black text-xs flex items-center gap-1.5 cursor-pointer disabled:opacity-50"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>{loading ? t('Simulating...', '模拟计算中...') : t('Simulate What-If Trajectory', '运行假设轨迹模拟')}</span>
        </button>}

        {whatIfProjection && (
          <div className="flex flex-wrap items-center gap-4 text-xs tabular-nums">
            <div>
              <span className="text-slate-400">{t('Peak Impact:', '巅峰影响力:')} </span>
              <span className="font-mono font-black text-emerald-300">
                {whatIfProjection.peak_impact_projected >= 0 ? '+' : ''}
                {whatIfProjection.peak_impact_projected.toFixed(2)}
              </span>
              <span className={`ml-1.5 font-mono font-bold ${deltaPeak >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                ({deltaPeak >= 0 ? '+' : ''}{deltaPeak.toFixed(2)})
              </span>
            </div>
            <div>
              <span className="text-slate-400">{t('All-Star+ Odds:', '全明星及以上概率:')} </span>
              <span className="font-mono font-black text-amber-300">
                {(
                  (whatIfProjection.tier_probabilities.find((x) => x.tier === 'superstar')?.probability || 0) +
                  (whatIfProjection.tier_probabilities.find((x) => x.tier === 'all_star')?.probability || 0)
                ).toFixed(1)}%
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
