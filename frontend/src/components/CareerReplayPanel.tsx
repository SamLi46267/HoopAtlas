import { Explanation } from './InfoTip';
import { useEffect, useState } from 'react';
import { History, Target } from 'lucide-react';
import { Area, CartesianGrid, ComposedChart, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { useLang } from '../i18n/LanguageContext';
import type { CareerReplay, ReplayCatalog, ReplayEntry, ReplayModel } from '../types';
import { ChartTooltipCard, ProjectionBandDetails, TooltipValues } from './ChartTooltip';
import { components, useForecast } from './ForecastSettings';
import { PlayerAvatar } from './PlayerAvatar';
import { NbaTierBadge } from './NbaTierBadge';
import { SkeletonLoader } from './SkeletonLoader';
import { TableScroll } from './TableScroll';
import { AgentReviewButton, type ReviewHandler } from './AgentReviewButton';

const models: ReplayModel[] = ['tiered', 'adaptive', ...components, 'persistence'];
const metrics = [
  ['ppg', 'Points per game', '场均得分'], ['impact_score', 'Impact score', '综合影响力'],
  ['rpg', 'Rebounds per game', '场均篮板'], ['apg', 'Assists per game', '场均助攻'],
  ['spg', 'Steals per game', '场均抢断'], ['bpg', 'Blocks per game', '场均盖帽'],
  ['ts_pct', 'True shooting', '真实命中率'], ['mpg', 'Minutes per game', '场均时间'],
  ['survival', 'Survival', '留存率'],
];
const season = (year: number) => `${year - 1}–${String(year).slice(-2)}`;
const percent = (value: number) => (value * 100).toFixed(1) + '%';

function replayBands(point: CareerReplay['future'][number], method: ReplayModel) {
  if (method === 'persistence') return null;
  return method === 'tiered' ? point.tiered : point.forecasts[method];
}

function useReplayLabels() {
  const { t } = useLang();
  const { labels } = useForecast();
  return { ...labels, adaptive: t('Adaptive · base', '自适应 · 原始') };
}

export function CareerReplayPanel({ onReview }: { onReview?: ReviewHandler }) {
  const { t } = useLang();
  const labels = useReplayLabels();
  const [catalog, setCatalog] = useState<ReplayCatalog | null>(null);
  const [entry, setEntry] = useState<ReplayEntry | null>(null);
  const [replay, setReplay] = useState<CareerReplay | null>(null);
  const [catalogFailed, setCatalogFailed] = useState(false);
  const [caseFailed, setCaseFailed] = useState(false);
  const [model, setModel] = useState<ReplayModel>('tiered');
  const [metric, setMetric] = useState('ppg');

  useEffect(() => {
    let active = true;
    api.getReplayCatalog().then((report) => {
      if (!active) return;
      setCatalog(report);
      setEntry(report.cases.find((item) => item.name === 'Kevin Durant' && item.season_number === 1)
        ?? report.cases[0] ?? null);
    }).catch(() => { if (active) setCatalogFailed(true); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!entry) return;
    let active = true;
    setCaseFailed(false);
    api.getCareerReplay(entry.origin, entry.player_id).then((result) => { if (active) setReplay(result); })
      .catch(() => { if (active) setCaseFailed(true); });
    return () => { active = false; };
  }, [entry]);

  const chooseOrigin = (year: number) => {
    if (!catalog) return;
    const choices = catalog.cases.filter((item) => item.origin === year);
    setEntry(choices.find((item) => item.player_id === entry?.player_id) ?? choices[0] ?? null);
  };
  const available = catalog?.cases.filter((item) => item.origin === entry?.origin)
    .sort((left, right) => left.name.localeCompare(right.name)) ?? [];
  const ready = replay && entry && replay.origin === entry.origin && replay.player_id === entry.player_id;
  return (
    <section id="career-replay" className="rounded-2xl border border-cyan-400/25 bg-[#0c1322] p-4 sm:p-5 space-y-5">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="section-label flex items-center gap-2"><History size={14} className="text-cyan-300" />{t('Historical replay · Out-of-time test', '历史重演 · 时间外检验')}</div>
          <h2 className="text-xl font-black text-white mt-1">{t('Career Replay', '职业生涯重演')}</h2>
          <Explanation label={t('Career Replay', '职业生涯重演')} className="block text-xs text-slate-400 mt-1">{t('Forecast the career before seeing what happened next.', '在揭晓未来之前预测职业生涯发展。')}</Explanation>
        </div>
        <span className="ml-auto rounded-full border border-cyan-400/25 bg-cyan-400/10 px-3 py-1 text-xs font-semibold text-cyan-300">{t('10-year reveal', '十年实绩揭晓')}</span>
        {onReview && ready && !caseFailed && catalog && <AgentReviewButton onClick={() => onReview({
          source: 'model', title: entry.name,
          evidence: { selected_model: model, metric, target_order: catalog.targets, replay },
        })} />}
        {catalog && <Explanation label={t('Replay eligibility', '重演条件')} className="block text-xs text-slate-400 leading-relaxed">{t(
        `All eligible first- and second-year cases in the selected cohort (at least ${catalog.min_games} games and ${catalog.min_minutes} minutes). Each model and its calibration use only outcomes available by that cutoff; the historical archive was assembled later. Legacy Hybrid is not replayed because its installed weights use later seasons.`,
        `包含该届所有符合条件的第一、二年球员（至少 ${catalog.min_games} 场、${catalog.min_minutes} 分钟）。模型及校准仅使用截止赛季已知的结果；历史档案为事后整理。经典混合模型的现有权重含后续赛季，因此不参与重演。`
        )}</Explanation>}
      </header>
      {catalogFailed ? <p role="status" className="text-sm text-amber-300">{t('Career replays are not installed yet.', '尚未安装职业生涯重演。')}</p>
        : !catalog ? <SkeletonLoader label={t('Loading replay cases…', '正在加载重演案例…')} />
        : !entry ? <p className="text-sm text-slate-400">{t('No eligible replay cases.', '暂无合格的重演案例。')}</p>
        : <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <label className="flex flex-col min-w-0 gap-1 text-xs text-slate-300 font-semibold">
              {t('Forecast cutoff', '预测截止赛季')}
              <select className="model-select w-full" value={entry.origin} onChange={(event) => chooseOrigin(Number(event.target.value))}>
                {Object.entries(catalog.origins).map(([year, count]) =>
                  <option key={year} value={year}>{season(Number(year))} · {t(count + ' cases', count + ' 个案例')}</option>)}
              </select>
            </label>
            <label className="flex flex-col min-w-0 gap-1 text-xs text-slate-300 font-semibold">
              {t('Replay player', '重演球员')}
              <select className="model-select w-full" value={entry.player_id} onChange={(event) =>
                setEntry(available.find((item) => item.player_id === event.target.value) ?? entry)}>
                {available.map((item) => <option key={item.player_id} value={item.player_id}>{item.name} · {item.season_number === 1 ? t('Year 1', '第 1 年') : t('Year 2', '第 2 年')}</option>)}
              </select>
            </label>
            <label className="flex flex-col min-w-0 gap-1 text-xs text-slate-300 font-semibold">
              {t('Replay model', '重演模型')}
              <select className="model-select w-full" value={model} onChange={(event) => setModel(event.target.value as ReplayModel)}>
                {models.map((key) => <option key={key} value={key}>{labels[key]}</option>)}
              </select>
            </label>
            <label className="flex flex-col min-w-0 gap-1 text-xs text-slate-300 font-semibold">
              {t('Replay statistic', '重演统计指标')}
              <select className="model-select w-full" value={metric} onChange={(event) => setMetric(event.target.value)}>
                {metrics.map(([key, english, chinese]) => <option key={key} value={key}>{t(english, chinese)}</option>)}
              </select>
            </label>
          </div>
          {caseFailed ? <p role="status" className="text-sm text-amber-300">{t('This replay could not be loaded. Choose another case.', '无法加载此案例，请选择其他案例。')}</p>
            : ready ? <ReplayResults replay={replay} targets={catalog.targets} model={model} metric={metric} selectModel={setModel} />
            : <SkeletonLoader label={t('Loading historical forecast…', '正在加载历史预测…')} />}
        </>}
    </section>
  );
}

function ReplayResults({ replay, targets, model, metric, selectModel }: { replay: CareerReplay; targets: string[]; model: ReplayModel; metric: string; selectModel: (model: ReplayModel) => void }) {
  const { t } = useLang();
  const labels = useReplayLabels();
  const position = targets.indexOf(metric);
  const survival = metric === 'survival';
  const base = survival ? 1 : replay.baseline[position];
  const format = (value: number | null) => value === null ? '—' : survival || metric === 'ts_pct'
    ? percent(value) : value.toFixed(metric === 'spg' || metric === 'bpg' ? 2 : 1);
  const errorText = (value: number) => survival ? value.toFixed(3) : metric === 'ts_pct'
    ? `${(value * 100).toFixed(1)} ${t('pp', '个百分点')}` : value.toFixed(2);
  const chart = [{
    year: replay.origin, age: replay.age, actual: base, median: base,
    range: !survival && model !== 'persistence' ? [base, base] : null,
    actualSurvival: 1, projectedSurvival: 1,
  }, ...replay.future.map((point) => {
    const prediction = replayBands(point, model);
    const band = prediction?.[position];
    return {
      year: point.season, age: replay.age + point.season - replay.origin,
      actual: point.actual[position], median: band?.[1] ?? base,
      range: !survival && band ? [band[0], band[2]] : null,
      actualSurvival: point.actual[targets.indexOf('survival')] ?? 0,
      projectedSurvival: prediction?.[targets.indexOf('survival')][1] ?? 1,
    };
  })];
  const future = chart.slice(1);
  const observed = future.filter((row) => row.actual !== null);
  const meanError = (method: ReplayModel) => observed.reduce((sum, row) => {
    const prediction = replayBands(replay.future[row.year - replay.origin - 1], method)?.[position][1] ?? base;
    const error = (row.actual ?? 0) - prediction;
    return sum + (survival ? error ** 2 : Math.abs(error));
  }, 0) / observed.length;
  const score = meanError(model);
  const naive = meanError('persistence');
  const inBand = observed.filter((row) => row.range && row.actual !== null
    && row.actual >= row.range[0] && row.actual <= row.range[1]).length;
  const hasBand = !survival && model !== 'persistence';
  const scoreKey = survival ? 'brier' : 'mae';
  const cohortRows = Object.values(replay.horizons);
  const cohortN = cohortRows.reduce((sum, row) => sum + row.scores[model][metric].n, 0);
  const cohortError = (method: ReplayModel) => cohortRows.reduce((sum, row) => {
    const entry = row.scores[method][metric];
    return sum + entry[scoreKey] * entry.n;
  }, 0) / cohortN;
  const errorLabel = survival ? t('Brier score', '布里尔分数') : t('Mean absolute error', '平均绝对误差');
  const coverageLabel = t('Within forecast range', '预测区间命中率');
  const comparison = models.map((method) => ({ method, player: meanError(method), cohort: cohortError(method) }));
  const bestPlayer = comparison.reduce((best, next) => next.player < best.player ? next : best);
  const bestCohort = comparison.reduce((best, next) => next.cohort < best.cohort ? next : best);

  return (
    <div className="space-y-4 profile-in">
      <div className="rounded-xl border border-slate-700/70 bg-slate-950/35 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex gap-3 items-center">
          <PlayerAvatar key={replay.player_id} playerId={replay.player_id} name={replay.name} rounded="2xl" size={54} />
          <div>
            <div className="text-base font-black text-white flex flex-wrap items-center gap-2">
              {replay.name} <NbaTierBadge tier={replay.nba_tier} />
            </div>
            <div className="text-xs text-cyan-300 font-semibold">{season(replay.origin)} · {replay.season_number === 1 ? t('First NBA season', 'NBA 第一赛季') : t('Second NBA season', 'NBA 第二赛季')} · {t('Age', '年龄')} {replay.age}</div>
          </div>
        </div>
        <div className="text-right text-xs text-slate-400 tabular-nums">
          <div className="text-sm font-bold text-slate-100">{format(base)} · {t('Cutoff value', '截止赛季数值')}</div>
          {Math.round(replay.minutes).toLocaleString()} {t('minutes played', '出场分钟')}
        </div>
      </div>
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-2 tabular-nums">
        <div className="stat-card rounded-xl border border-cyan-400/20 bg-cyan-400/5 p-3">
          <div className="text-xs text-slate-400">{t('Player', '球员')} · {errorLabel} · {observed.length}/10</div>
          <div className="text-xl font-black text-cyan-300 mt-1">{observed.length ? errorText(score) : '—'}</div>
          <Explanation label={t('Scored seasons', '有效赛季')} className="block text-[11px] text-slate-400">{observed.length}/10 {t('scored seasons', '个有效赛季')}</Explanation>
        </div>
        <div className="stat-card rounded-xl border border-slate-700/70 bg-slate-950/35 p-3">
          <div className="text-xs text-slate-400">{t('No-change baseline', '保持不变基线')}</div>
          <div className="text-xl font-black text-slate-100 mt-1">{observed.length ? errorText(naive) : '—'}</div>
          <Explanation label={t('No-change baseline', '保持不变基线')} className="block text-[11px] text-slate-400">{t('Lower is better', '越低越好')}</Explanation>
        </div>
        <div className="stat-card rounded-xl border border-amber-400/20 bg-amber-400/5 p-3">
          <div className="text-xs text-slate-400">{hasBand ? `80% · ${coverageLabel}` : t('NBA seasons with 10+ games', '出战至少 10 场的赛季')}</div>
          <div className="text-xl font-black text-amber-300 mt-1">{hasBand ? observed.length ? percent(inBand / observed.length) : '—' : `${future.filter((row) => row.actualSurvival === 1).length}/10`}</div>
          <Explanation label={t('Forecast coverage', '预测覆盖率')} className="block text-[11px] text-slate-400">{hasBand ? t('Nominal 80% range', '名义 80% 区间') : t('Observed, not predicted', '真实结果，非预测')}</Explanation>
        </div>
        <div className="stat-card rounded-xl border border-slate-700/70 bg-slate-950/35 p-3">
          <div className="text-xs text-slate-400">{t('Cohort', '同期球员')} · {errorLabel} · n={replay.sample}</div>
          <div className={`text-xl font-black mt-1 ${cohortError(model) < cohortError('persistence') ? 'text-emerald-300' : 'text-slate-100'}`}>{errorText(cohortError(model))}</div>
          <Explanation label={t('Cohort', '同期球员')} className="block text-[11px] text-slate-400">{replay.sample} {t('players', '名球员')} · {t('Baseline', '基线')} {errorText(cohortError('persistence'))}</Explanation>
        </div>
      </div>
      <div className="rounded-xl border border-slate-800 bg-slate-950/30 p-3">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-300 mb-2">
          <span className="flex items-center gap-1.5"><span className="w-4 border-t-2 border-cyan-300" />{t('Actual', '实际')}</span>
          <span className="flex items-center gap-1.5"><span className="w-4 border-t-2 border-dashed border-amber-400" />{labels[model]}</span>
          {hasBand && <span className="flex items-center gap-1.5"><span className="w-4 h-2 rounded-sm bg-amber-400/25 border border-amber-400/70" />{t('Forecast range', '预测区间')}</span>}
          <span className="ml-auto flex items-center gap-1.5 text-slate-400"><Target size={12} />{t('All inputs through', '数据截止于')} {season(replay.origin)}</span>
          <Explanation label={t('Missing seasons', '缺失赛季')} className="block text-xs text-slate-400 mt-2">{t('Missing actual points indicate fewer than 10 NBA games, not zero production. Survival is evaluated separately each year; long-term departures are not assumed to be irreversible.',
          '缺失的实际数值表示该赛季 NBA 出战不足 10 场，并非表现为零。留存率每年单独评估，不假设离开联盟后不能回归。')}</Explanation>
        </div>
        <div className="w-full h-[300px]" role="region" aria-label={t('Actual versus historical forecast chart', '实际值与历史预测对比图')}>
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={chart} margin={{ top: 16, right: 12, left: -6, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--lab-chart-grid)" />
              <XAxis dataKey="year" tickFormatter={(year) => season(year)} tick={{ fontSize: 10, fill: 'var(--lab-chart-axis)' }} stroke="var(--lab-chart-grid)" minTickGap={12} />
              <YAxis domain={survival ? [0, 1] : ['auto', 'auto']} tickFormatter={(value) =>
                survival || metric === 'ts_pct' ? (value * 100).toFixed(0) + '%' : Number(value).toFixed(metric === 'spg' || metric === 'bpg' ? 1 : 0)}
                tick={{ fontSize: 11, fill: 'var(--lab-chart-axis)' }} stroke="var(--lab-chart-grid)" />
              <ReferenceLine x={replay.origin} stroke="var(--lab-chart-axis)" strokeDasharray="3 4" />
              {hasBand && <Area type="linear" dataKey="range" stroke="#f59e0b" strokeOpacity={0.4} fill="#f59e0b" fillOpacity={0.15} isAnimationActive={false} />}
              <Line type="linear" dataKey="median" stroke="#fbbf24" strokeWidth={2.7} strokeDasharray="6 4" dot={{ r: 3 }} isAnimationActive={false} />
              <Line type="linear" dataKey="actual" stroke="#22d3ee" strokeWidth={2.9} dot={{ r: 3.5 }} isAnimationActive={false} />
              <Tooltip content={({ active, payload }) => {
                if (!active || !payload?.length) return null;
                const row = payload[0].payload as typeof chart[number];
                return <ChartTooltipCard title={season(row.year)} subtitle={t(`Age ${row.age} · ${row.year === replay.origin ? 'Cutoff' : 'Revealed actual'}`, `${row.age} 岁 · ${row.year === replay.origin ? '截止赛季' : '已揭晓实际结果'}`)}>
                  <TooltipValues rows={[
                    { label: t('Actual', '实际'), value: format(row.actual), color: '#22d3ee' },
                    { label: t('Played 10+ games', '出战至少 10 场'), value: row.actualSurvival ? t('Yes', '是') : t('No', '否') },
                  ]} />
                  {row.year !== replay.origin && (row.range ? <ProjectionBandDetails band={{ floor: row.range[0], median: row.median, ceiling: row.range[1] }}
                    survival={row.projectedSurvival * 100} format={format} /> : <TooltipValues rows={[
                    { label: t('Predicted', '预测'), value: format(row.median), color: '#fbbf24' },
                    ...(!survival ? [{ label: t('Survival probability', '留在联盟概率'), value: percent(row.projectedSurvival), color: '#34d399' }] : []),
                  ]} />)}
                </ChartTooltipCard>;
              }} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>
      <details className="rounded-xl border border-slate-800 px-3 py-2.5 text-xs text-slate-300">
        <summary className="cursor-pointer font-semibold">
          {t('Compare all replay models', '比较全部重演模型')}
          {observed.length > 0 && <span className="ml-2 font-normal text-cyan-300">{t('Lowest player error', '球员最低误差')} · {labels[bestPlayer.method]} {errorText(bestPlayer.player)}</span>}
          <span className="ml-2 font-normal text-slate-400">{t('Lowest cohort error', '同期最低误差')} · {labels[bestCohort.method]} {errorText(bestCohort.cohort)}</span>
        </summary>
        <div className="mt-3">
          <TableScroll label={t('Replay model comparison', '重演模型对比')}>
            <table className="w-full min-w-[360px] tabular-nums">
              <thead className="text-slate-400"><tr>
                <th className="px-2 py-2 text-left">{t('Model', '模型')}</th>
                <th className="px-2 py-2 text-right">{t('Player error', '球员误差')}</th>
                <th className="px-2 py-2 text-right">{t('Cohort error', '同期误差')}</th>
              </tr></thead>
              <tbody className="divide-y divide-slate-800">
                {comparison.map((row) => <tr key={row.method} className={row.method === model ? 'bg-amber-400/10' : ''}>
                  <th className="px-2 py-2 text-left"><button type="button" aria-pressed={model === row.method}
                    onClick={() => selectModel(row.method)} className="text-cyan-300 cursor-pointer hover:underline">{labels[row.method]}</button></th>
                  <td className="px-2 text-right">{observed.length ? errorText(row.player) : '—'}</td>
                  <td className="px-2 text-right">{errorText(row.cohort)}</td>
                </tr>)}
              </tbody>
            </table>
          </TableScroll>
          <p className="mt-2 text-slate-400">{t('These rankings are measured after revealing the future. They are not used to select the original forecast weights.', '此排名在揭晓未来后计算，不用于原预测模型的权重选择。')}</p>
        </div>
      </details>
      <details className="rounded-xl border border-slate-800 px-3 py-2.5 text-xs text-slate-300">
        <summary className="cursor-pointer font-semibold">{t('Season-by-season results & calibration cutoffs', '逐赛季实绩、预测及校准截止点')}</summary>
        <div className="mt-3">
          <TableScroll label={t('Historical career replay results', '职业生涯重演结果')}>
            <table className="w-full min-w-[720px] text-left tabular-nums">
              <thead className="text-slate-400"><tr>{[
                t('Season / Age', '赛季 / 年龄'), t('Actual', '实际'), t('Predicted', '预测'),
                t('Floor – Ceiling', '下限 – 上限'), t('Survival %', '留存率'), t('Cohort error', '同期误差'), t('Calibration origins', '校准起点'),
              ].map((title) => <th className="px-2 py-2" key={title}>{title}</th>)}</tr></thead>
              <tbody className="divide-y divide-slate-800">
                {future.map((row, index) => {
                  const horizon = replay.horizons[index + 1];
                  return <tr key={row.year}>
                    <th className="px-2 py-2 font-semibold">{season(row.year)} · {row.age}</th>
                    <td className="px-2 text-cyan-300">{format(row.actual)}</td>
                    <td className="px-2 text-amber-300">{format(row.median)}</td>
                    <td className="px-2">{row.range ? `${format(row.range[0])} – ${format(row.range[1])}` : '—'}</td>
                    <td className="px-2">{percent(row.projectedSurvival)}</td>
                    <td className="px-2">{errorText(horizon.scores[model][metric][scoreKey])} · n={horizon.scores[model][metric].n}</td>
                    <td className="px-2 text-slate-400">{horizon.calibration_origins.join(' / ')}{horizon.calibration_horizon !== index + 1 && t(` · borrowed +${horizon.calibration_horizon}yr`, ` · 借用第 ${horizon.calibration_horizon} 年`)}</td>
                  </tr>;
                })}
              </tbody>
            </table>
          </TableScroll>
          <p className="mt-2 text-slate-400 leading-relaxed">{t('The cohort score pools errors over its evaluated player-seasons. For the earliest long horizons, insufficient earlier calibration is handled with shorter-horizon weights and widened ranges, not future results.',
            '同期误差合并各有效球员赛季。最早的长周期若缺少历史校准数据，则借用较短跨度的权重并扩大预测区间，而不使用未来结果。')}</p>
        </div>
      </details>
    </div>
  );
}
