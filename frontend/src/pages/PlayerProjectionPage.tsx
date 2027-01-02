import { useEffect, useState } from 'react';
import { ArrowLeft, BarChart3, CheckCircle2, Layers, ShieldAlert, Sparkles } from 'lucide-react';
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip } from 'recharts';
import { api } from '../api/client';
import type { HistoricalComp, PlayerDetailResponse, ProjectionResponse } from '../types';
import { useLang } from '../i18n/LanguageContext';
import { ProjectionFanChart } from '../components/ProjectionFanChart';
import { ModelPicker, useForecast } from '../components/ForecastSettings';
import { ShotProfile } from '../components/ShotProfile';
import { WhatIfPanel } from '../components/WhatIfPanel';
import { PlayerAvatar } from '../components/PlayerAvatar';
import { NbaTierBadge } from '../components/NbaTierBadge';
import { Explanation, InfoTip } from '../components/InfoTip';
import { TableScroll } from '../components/TableScroll';
import { SkeletonLoader } from '../components/SkeletonLoader';
import { SeriesTooltip } from '../components/ChartTooltip';
import { AgentReviewButton, type ReviewHandler } from '../components/AgentReviewButton';
import type { CareerSeason } from '../api/careerHistory';
import { useMeasurements } from '../components/MeasurementSettings';

interface PlayerProjectionPageProps {
  playerId: string | null;
  rookie: boolean;
  onBack: () => void;
  onSelectPlayer: (playerId: string) => void;
  onReview?: ReviewHandler;
}

export function PlayerProjectionPage({ playerId, rookie, onBack, onSelectPlayer, onReview }: PlayerProjectionPageProps) {
  const { t } = useLang();
  const { length, weight } = useMeasurements();
  const [detail, setDetail] = useState<PlayerDetailResponse | null>(null);
  const [proj, setProj] = useState<ProjectionResponse | null>(null);
  const [metric, setMetric] = useState('impact_score');
  const [showCareer, setShowCareer] = useState(false);
  const [whatIfProj, setWhatIfProj] = useState<ProjectionResponse | null>(null);
  const [whatIfAdjustments, setWhatIfAdjustments] = useState<Record<string, number> | null>(null);
  const [overlayComp, setOverlayComp] = useState<HistoricalComp | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string>('');

  const targetId = playerId || '5142718'; // Default to AJ Dybantsa
  const { model } = useForecast();

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    setOverlayComp(null);
    setWhatIfProj(null);
    setWhatIfAdjustments(null);
    Promise.all([api.getPlayer(targetId), api.getPlayerProjection(targetId, model, rookie)])
      .then(([d, p]) => {
        if (!active) return;
        setDetail(d);
        setProj(p);
      })
      .catch((e) => {
        if (!active) return;
        setError(String(e));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [targetId, model, rookie]);

  if (loading) {
    return <SkeletonLoader label={t('Calculating forecasts and matching historical players…', '正在计算预测并匹配历史相似球员…')} />;
  }

  if (error || !detail || !proj) {
    return (
      <div className="rounded-2xl border border-rose-500/40 bg-rose-500/10 p-6 text-rose-200 space-y-3">
        <div>{error || t('Player not found.', '未找到球员信息。')}</div>
        <button onClick={onBack} className="px-3 py-1.5 rounded-lg bg-slate-800 text-xs text-white cursor-pointer">
          {t('Back to Explorer', '返回球员库')}
        </button>
      </div>
    );
  }

  const p = detail.player;
  const latestSeason = detail.seasons.find((season) => season.season === proj.current_season);
  const historicalRookie = rookie && proj.current_season !== p.latest_season;
  const dna = detail.dna;
  const radarData = dna ? Object.entries(dna.scores).map(([key, score]) => ({
    dimension: t(dna.dim_labels[key]?.en || key, dna.dim_labels[key]?.zh || key),
    score,
  })) : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-amber-300 cursor-pointer"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>{t('Back to Explorer', '返回球员库')}</span>
        </button>
        <ModelPicker />
        {onReview && <AgentReviewButton onClick={() => onReview({
          source: 'projection', title: p.full_name,
          evidence: {
            player_id: targetId, requested_model: model, rookie, metric,
            seasons: detail.seasons.filter((season) => season.season <= proj.current_season),
            dna: historicalRookie ? undefined : detail.dna, forecast: proj,
            comparison_overlay: overlayComp,
            scenario: whatIfProj ? { adjustments: whatIfAdjustments, forecast: whatIfProj } : null,
          },
        })} />}
      </div>

      {historicalRookie && (
        <div className="flex items-center gap-3 flex-wrap text-sm font-semibold text-cyan-300">
          {latestSeason?.season_label} · {t('Rookie season with today’s model', '新秀赛季 · 使用当前模型回看')}
          <button type="button" className="text-xs text-slate-200 hover:text-amber-300 underline underline-offset-4 cursor-pointer"
            onClick={() => onSelectPlayer(targetId)}>{t('View latest season', '查看最新赛季')}</button>
        </div>
      )}
      {/* Player Header Card */}
      <div className="rounded-2xl border border-slate-800 bg-gradient-to-br from-[#0f172a] via-[#0c1322] to-[#0a101d] p-5 flex flex-col md:flex-row items-start md:items-center gap-5">
        <PlayerAvatar playerId={p.player_id} src={p.headshot_url} name={p.full_name} size={96} rounded="2xl" />
        <div className="flex-1 min-w-0 space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-black text-white">{p.full_name}</h1>
            <NbaTierBadge tier={proj.nba_tier} />
            <span className="px-2 py-0.5 rounded bg-slate-800 text-xs font-bold text-slate-200">{p.position}</span>
            {!historicalRookie && p.is_active_starter && (
              <span className="px-2 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/35 text-[11px] font-bold text-emerald-300">
                {t('Active quiz pool', '现役匹配池')}
              </span>
            )}
            {!historicalRookie && detail.dna && (
              <span className="px-2 py-0.5 rounded bg-amber-500/15 border border-amber-500/35 text-[11px] font-semibold text-amber-300">
                {t(detail.dna.archetype_en, detail.dna.archetype_zh)}
              </span>
            )}
          </div>
          <div className="text-xs text-slate-400 flex flex-wrap gap-x-4 gap-y-1">
            <span>{latestSeason?.team || p.latest_team || 'NBA'}</span>
            <span>{t(`Age ${latestSeason?.age ?? '—'}`, `年龄 ${latestSeason?.age ?? '—'}`)}</span>
            <span>{length(p.height_in)} / {weight(p.weight_lbs)}</span>
            {p.draft_info && <span className="text-amber-300/90">{p.draft_info}</span>}
          </div>
          <p className="text-sm text-slate-200 pt-1">
            {t(proj.scouting_report.summary_en, proj.scouting_report.summary_zh)}
          </p>
        </div>

        {/* Snapshot Box */}
        {latestSeason && (
          <div className="grid grid-cols-3 sm:grid-cols-6 md:grid-cols-3 gap-2 shrink-0">
            {[
              { l: 'PPG', v: Number(latestSeason.ppg).toFixed(1) },
              { l: 'RPG', v: Number(latestSeason.rpg).toFixed(1) },
              { l: 'APG', v: Number(latestSeason.apg).toFixed(1) },
              { l: 'TS%', v: `${(Number(latestSeason.ts_pct) * 100).toFixed(1)}%` },
              { l: 'MPG', v: Number(latestSeason.mpg).toFixed(1) },
              { l: t('Peak Imp', '巅峰影响'), v: proj.projection.length ? `${proj.peak_impact_projected >= 0 ? '+' : ''}${proj.peak_impact_projected.toFixed(1)}` : '—', gold: true },
            ].map((s) => (
              <div key={s.l} className="rounded-lg bg-slate-900/80 border border-slate-800 px-3 py-2 text-center">
                <div className="text-[10px] text-slate-400 uppercase">{s.l}</div>
                <div className={`text-sm font-black tabular-nums ${s.gold ? 'text-amber-400' : 'text-white'}`}>
                  {s.v}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Main Projection Fan Chart (with optional Comp & What-If overlays) */}
      <ProjectionFanChart projection={proj} overlayComp={overlayComp} whatIfProjection={whatIfProj}
        selectedMetric={metric} onMetricChange={setMetric} career={detail.seasons as CareerSeason[]}
        showCareer={showCareer} onCareerChange={setShowCareer} />

      {/* Interactive What-If Development Simulator */}
      <WhatIfPanel
        playerId={targetId}
        baseProjection={proj}
        whatIfProjection={whatIfProj}
        onResult={(forecast, adjustments) => {
          setWhatIfProj(forecast);
          setWhatIfAdjustments(adjustments ?? null);
        }}
        onMetricChange={setMetric}
      />
      <section className="rounded-2xl border border-slate-800 bg-[#0c1322] p-4 sm:p-5 space-y-4" aria-label={t('10-Dimension Playstyle DNA', '10维球风 DNA')}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-amber-400" />
            {t('10-Dimension Playstyle DNA', '10维球风 DNA')}
          </h3>
          {dna && <span className="text-xs font-semibold text-slate-400">
            {t('Career prime', '生涯巅峰期')} · {dna.prime_years}
          </span>}
        </div>
        {dna ? (
          <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] gap-5 items-center">
            <div className="w-full min-w-0 h-[320px] sm:h-[380px]">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={radarData} outerRadius="62%">
                  <PolarGrid stroke="var(--lab-chart-grid)" />
                  <PolarAngleAxis dataKey="dimension" tick={{ fill: 'var(--lab-chart-axis)', fontSize: 10 }} />
                  <PolarRadiusAxis angle={30} domain={[0, 100]} tickCount={5} tick={{ fill: 'var(--lab-chart-axis)', fontSize: 10 }} />
                  <Radar name={p.full_name} dataKey="score" stroke="#f59e0b" fill="#f59e0b" fillOpacity={0.25} strokeWidth={2.5} dot={{ r: 3 }} animationDuration={450} />
                  <Tooltip content={(props) => <SeriesTooltip {...props} />} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-2">
              <div className="text-sm font-bold text-amber-300">{t(dna.archetype_en, dna.archetype_zh)}</div>
              <dl className="space-y-1.5">
                {radarData.map(({ dimension, score }) => (
                  <div key={dimension} className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-1 items-center">
                    <dt className="text-xs text-slate-300">{dimension}</dt>
                    <dd className="text-xs font-bold text-amber-300 tabular-nums">{score.toFixed(1)}</dd>
                    <div aria-hidden="true" className="col-span-2 h-1.5 rounded-full bg-slate-800 overflow-hidden">
                      <div className="h-full rounded-full bg-amber-500 transition-all duration-500" style={{ width: `${score}%` }} />
                    </div>
                  </div>
                ))}
              </dl>
            </div>
          </div>
        ) : <p className="text-sm text-slate-400">{t('No calibrated playstyle profile is available for this player.', '该球员暂无经过校准的球风档案。')}</p>}
      </section>
      <ShotProfile projection={proj} />

      {/* Projection Drivers (Why this projection?) */}
      {proj.projection_drivers && proj.projection_drivers.length > 0 && (
        <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-5 space-y-3">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-cyan-400" />
            <h3 className="text-sm font-bold text-white">
              {proj.forecast_model === 'legacy'
                ? t('ML drivers before blending', '融合前的机器学习归因')
                : t('Projection drivers', '预测归因分析')}
              {import.meta.env.MODE === 'pages' && proj.projection.length < 10 && <Explanation label={t('Archived model drivers', '存档模型归因')} className="ml-2 text-xs font-normal">
                {t('Drivers use the original model horizon.', '归因采用原模型时间跨度。')}
              </Explanation>}
            </h3>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {proj.projection_drivers.map((drv) => {
              const isPos = drv.delta >= 0;
              const barPct = Math.min(100, (Math.abs(drv.delta) / 2.5) * 100);
              return (
                <div key={drv.key} className="rounded-xl border border-slate-800 bg-slate-900/60 p-3 space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-200">{t(drv.label_en, drv.label_zh)}</span>
                    <span className={`font-mono font-black tabular-nums ${isPos ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {isPos ? '+' : ''}{drv.delta.toFixed(2)}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${isPos ? 'bg-emerald-400' : 'bg-rose-400'}`}
                      style={{ width: `${barPct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Tier Odds + Scouting Report */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 rounded-2xl border border-slate-800 bg-[#0c1322] p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Layers className="w-4 h-4 text-amber-400" />
            <h3 className="text-sm font-bold text-white">
              {t('5-Year Career Outcome Odds', '未来 5 年巅峰层级概率')}
            </h3>
          </div>
          <div className="space-y-3">
            {proj.tier_probabilities.map((tp) => (
              <div key={tp.tier} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-200">{t(tp.label_en, tp.label_zh)}</span>
                  <span className="font-mono font-bold tabular-nums" style={{ color: tp.color }}>
                    {tp.probability.toFixed(1)}%
                  </span>
                </div>
                <div className="h-2.5 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{ width: `${Math.min(100, tp.probability)}%`, backgroundColor: tp.color }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-7 rounded-2xl border border-slate-800 bg-[#0c1322] p-5 grid grid-cols-1 sm:grid-cols-2 gap-5">
          <div className="space-y-2.5">
            <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-400">
              <CheckCircle2 className="w-4 h-4" />
              <span>{t('Key Strengths', '核心优势')}</span>
            </div>
            <ul className="space-y-2">
              {(t('en', 'zh') === 'zh' ? proj.scouting_report.strengths_zh : proj.scouting_report.strengths_en).map(
                (item, i) => (
                  <li key={i} className="text-sm text-slate-200 bg-emerald-500/8 border border-emerald-500/20 rounded-lg px-3 py-2">
                    {item}
                  </li>
                )
              )}
            </ul>
          </div>
          <div className="space-y-2.5">
            <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-amber-400">
              <ShieldAlert className="w-4 h-4" />
              <span>{t('Development Swing Skills', '关键进化项')}</span>
            </div>
            <ul className="space-y-2">
              {(t('en', 'zh') === 'zh' ? proj.scouting_report.swing_skills_zh : proj.scouting_report.swing_skills_en).map(
                (item, i) => (
                  <li key={i} className="text-sm text-slate-200 bg-amber-500/8 border border-amber-500/20 rounded-lg px-3 py-2">
                    {item}
                  </li>
                )
              )}
            </ul>
          </div>
        </div>
      </div>

      {/* Historical Similarity Comps (Clickable Overlay) */}
      <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-cyan-400" />
            <h3 className="text-sm font-bold text-white">
              {t('Historical Career Comps (Click to overlay curve)', '历史相似轨迹模板（点击叠加对比曲线）')}
              <InfoTip term="comps" />
            </h3>
          </div>
          {overlayComp && (
            <button
              onClick={() => setOverlayComp(null)}
              className="text-xs px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-cyan-300 cursor-pointer"
            >
              {t('Clear overlay', '清除叠加曲线')}
            </button>
          )}
        </div>

        {!proj.comps.length && <p className="text-sm text-slate-400">{t('No earlier comparable seasons in the research window. Switch to Legacy Hybrid for retrospective comparisons.', '研究区间内暂无更早的相似赛季。切换至经典混合模型可查看回顾性对比。')}</p>}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {proj.comps.map((c) => {
            const active = overlayComp?.player_id === c.player_id && overlayComp.comp_season === c.comp_season;
            return (
              <div
                key={`${c.player_id}-${c.comp_season}`}
                onClick={() => setOverlayComp(active ? null : c)}
                className={`lift-card rounded-xl border p-3 cursor-pointer transition-all ${
                  active
                    ? 'border-cyan-400 bg-cyan-500/15 shadow-lg shadow-cyan-500/10'
                    : 'border-slate-800 bg-slate-900/60 hover:border-slate-600'
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <PlayerAvatar playerId={c.player_id} src={c.headshot_url} name={c.full_name} size={40} />
                  <button type="button" aria-pressed={active} aria-label={t(`Toggle overlay for ${c.full_name}`, `切换 ${c.full_name} 的对比曲线`)}
                    onClick={(event) => { event.stopPropagation(); setOverlayComp(active ? null : c); }}
                    className="min-w-0 text-left cursor-pointer">
                    <div className="text-xs font-bold text-white truncate">{c.full_name}</div>
                    <div className="text-[11px] text-slate-400">
                      {c.comp_season_label} · {t(`Age ${c.comp_age}`, `${c.comp_age}岁`)}
                      {c.overlap != null && <span className="block">{t('Shared inputs', '共有指标')} · {c.overlap}/{c.possible}</span>}
                    </div>
                  </button>
                </div>
                <div className="mt-2.5 flex items-center justify-between text-[11px]">
                  <span className="text-cyan-300 font-bold tabular-nums">{c.similarity_pct}% {t('Match', '相似')}</span>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onSelectPlayer(c.player_id);
                    }}
                    className="text-slate-400 hover:text-amber-300 underline cursor-pointer"
                  >
                    {t('View', '查看')}
                  </button>
                </div>
                <div className="mt-1.5 text-[11px] text-slate-300 tabular-nums">
                  {c.base_stats.ppg.toFixed(1)} PTS · {c.base_stats.rpg.toFixed(1)} REB · {c.base_stats.apg.toFixed(1)} AST
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Career Stats Table */}
      <div className="rounded-2xl border border-slate-800 bg-[#0c1322] overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 text-xs font-bold uppercase tracking-wider text-slate-400">
          {t('Historical Season Log (1990–2027)', '历史赛季数据表 (1990–2027)')}
        </div>
        <TableScroll label={t('Historical season statistics', '历史赛季数据')}>
          <table className="w-full min-w-[1040px] text-xs">
            <thead className="bg-slate-900/70 text-slate-400">
              <tr>
                {['Season', 'Tm', 'Age', 'GP', 'MPG', 'PPG', 'RPG', 'APG', 'SPG', 'BPG', 'FG%', '3P%', 'FT%', 'TS%', 'rTS%', 'Impact'].map((h) => (
                  <th key={h} className="px-3 py-2 text-right first:text-left font-semibold whitespace-nowrap">
                    {h === 'Season' ? t('Season', '赛季') : h === 'Tm' ? t('Tm', '球队') : h === 'Age' ? t('Age', '年龄') : h === 'Impact' ? t('Impact', '影响力') : h}
                    {h === 'TS%' && <InfoTip term="ts_pct" />}
                    {h === 'rTS%' && <InfoTip term="rts_pct" />}
                    {h === 'Impact' && <InfoTip term="impact_score" />}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50 tabular-nums">
              {detail.seasons.map((s) => (
                <tr key={s.season} className="hover:bg-slate-800/40">
                  <td className="px-3 py-2 font-mono text-slate-200">{s.season_label}</td>
                  <td className="px-3 py-2 text-right text-slate-400">{s.team}</td>
                  <td className="px-3 py-2 text-right">{s.age}</td>
                  <td className="px-3 py-2 text-right">{s.gp}</td>
                  <td className="px-3 py-2 text-right">{Number(s.mpg).toFixed(1)}</td>
                  <td className="px-3 py-2 text-right font-bold text-white">{Number(s.ppg).toFixed(1)}</td>
                  <td className="px-3 py-2 text-right">{Number(s.rpg).toFixed(1)}</td>
                  <td className="px-3 py-2 text-right">{Number(s.apg).toFixed(1)}</td>
                  <td className="px-3 py-2 text-right">{Number(s.spg).toFixed(1)}</td>
                  <td className="px-3 py-2 text-right">{Number(s.bpg).toFixed(1)}</td>
                  <td className="px-3 py-2 text-right">{Number(s.fg_pct).toFixed(1)}</td>
                  <td className="px-3 py-2 text-right">{Number(s.fg3_pct).toFixed(1)}</td>
                  <td className="px-3 py-2 text-right">{Number(s.ft_pct).toFixed(1)}</td>
                  <td className="px-3 py-2 text-right">{(Number(s.ts_pct) * 100).toFixed(1)}%</td>
                  <td className="px-3 py-2 text-right text-slate-300 whitespace-nowrap">
                    {typeof s.rts_pct === 'number' ? `${s.rts_pct >= 0 ? '+' : ''}${(s.rts_pct * 100).toFixed(1)} ${t('pp', '百分点')}` : '—'}
                  </td>
                  <td className={`px-3 py-2 text-right font-bold ${Number(s.impact_score) >= 3 ? 'text-amber-400' : 'text-cyan-300'}`}>
                    {Number(s.impact_score) >= 0 ? '+' : ''}{Number(s.impact_score).toFixed(1)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>
      </div>
    </div>
  );
}
