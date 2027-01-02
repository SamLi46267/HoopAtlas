import { useEffect, useMemo, useState } from 'react';
import { GitCompare, Plus, Search, X } from 'lucide-react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import { primeStat } from '../api/explorerRoster';
import type { CompareEntry, PlayerRow, ProjectionPoint } from '../types';
import { useLang } from '../i18n/LanguageContext';
import { PlayerAvatar } from '../components/PlayerAvatar';
import { NbaTierBadge } from '../components/NbaTierBadge';
import { ChartTooltipCard, ProjectionBandDetails, SeriesTooltip, TooltipValues } from '../components/ChartTooltip';
import { SkeletonLoader } from '../components/SkeletonLoader';
import { ModelPicker, useForecast } from '../components/ForecastSettings';
import { ShotProfile } from '../components/ShotProfile';
import { Explanation, InfoTip } from '../components/InfoTip';
import { AgentReviewButton, type ReviewHandler } from '../components/AgentReviewButton';
import { actualPoints, alignmentKey, careerAlignment, forecastPoints } from '../api/careerHistory';
import { CareerToggle } from '../components/CareerToggle';
import { useMeasurements } from '../components/MeasurementSettings';
import { TableScroll } from '../components/TableScroll';

interface ComparePageProps {
  onSelectPlayer: (playerId: string, rookie?: boolean) => void;
  onReview?: ReviewHandler;
  prime: boolean;
  onPrimeMode: (prime: boolean) => void;
  primePlayers: PlayerRow[];
  onPrimeChange: (players: PlayerRow[]) => void;
}

const COLORS = ['#f59e0b', '#38bdf8', '#10b981'];

const PRESETS = [
  {
    en: 'Rookies · AJ vs. KD vs. Ant',
    zh: '新秀赛季 · AJ vs 杜兰特 vs 爱德华兹',
    rookie: true,
    ids: ['5142718', '3202', '4594268'],
  },
  {
    en: 'Wembanyama vs. Jokic vs. Giannis',
    zh: '文班亚马 vs 约基奇 vs 字母哥',
    ids: ['5104157', '3112335', '3032977'],
  },
  {
    en: 'Curry vs. Luka vs. Shai',
    zh: '库里 vs 东契奇 vs 亚历山大',
    ids: ['3975', '3945274', '4278073'],
  },
  {
    en: 'Median Impact · Giddey, Stewart & Miller',
    zh: '影响力中位组 · 吉迪、斯图尔特与米勒',
    ids: ['4871145', '4432810', '4433287'],
  },
];

function PrimeStats({ players }: { players: PlayerRow[] }) {
  const { t } = useLang();
  const metrics = [
    ['impact_score', t('Impact', '影响力')], ['ppg', t('PTS', '得分')], ['rpg', t('REB', '篮板')],
    ['apg', t('AST', '助攻')], ['spg', t('STL', '抢断')], ['bpg', t('BLK', '盖帽')],
    ['ts_pct', t('TS%', '真实命中率')], ['fg_pct', t('FG%', '投篮命中率')],
    ['fg3_pct', t('3P%', '三分命中率')], ['ft_pct', t('FT%', '罚球命中率')],
    ['tov', t('TOV', '失误')], ['mpg', t('MPG', '场均分钟')], ['gp', t('Games', '场次')],
  ] as const;
  const label = t('Prime season comparison', '巅峰赛季对比');
  return (
    <section className="rounded-2xl border border-slate-800 bg-[#0c1322] overflow-hidden">
      <h2 className="p-4 text-sm font-bold text-white">{label} <InfoTip term="player_pool" /></h2>
      <TableScroll label={label}>
        <table className="w-full text-sm text-center">
          <thead className="bg-slate-900/70">
            <tr>
              <th scope="col" className="px-4 text-left text-slate-400">{t('Player', '球员')}</th>
              {players.map((player, index) => (
                <th key={player.player_id} scope="col" className="min-w-40 px-3 py-4">
                  <div style={{ color: COLORS[index] }}>{player.full_name}</div>
                  <div className="mt-1 text-white">{player.season_label} · {player.team || 'NBA'}</div>
                  <div className="mb-2 text-xs text-slate-300">{t(`Age ${player.age}`, `${player.age} 岁`)}</div>
                  <NbaTierBadge tier={player.nba_tier} />
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {metrics.map(([key, name]) => {
              const percentage = key.endsWith('_pct');
              const values = players.map(player => primeStat(player[key], key));
              const valid = values.filter(value => value !== null);
              const best = key === 'tov' ? Math.min(...valid) : Math.max(...valid);
              return (
                <tr key={key} className="hover:bg-slate-800/40">
                  <th scope="row" className="px-4 py-2 text-left whitespace-nowrap text-slate-300">
                    {name}{(key === 'impact_score' || key === 'ts_pct') && <InfoTip term={key} />}
                  </th>
                  {values.map((value, index) => (
                    <td key={players[index].player_id} className={valid.length > 1 && value === best
                      ? 'font-bold text-amber-300 bg-amber-500/5' : 'text-slate-200'}>
                      {value === null ? '—' : value.toFixed(key === 'gp' ? 0 : 1) + (percentage ? '%' : '')}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </TableScroll>
    </section>
  );
}

export function ComparePage({ onSelectPlayer, onReview, prime, onPrimeMode, primePlayers, onPrimeChange }: ComparePageProps) {
  const { lang, t } = useLang();
  const { length, weight } = useMeasurements();
  const { model } = useForecast();
  const [selectedIds, setSelectedIds] = useState<string[]>(['5142718', '5104157', '4594268']);
  const [entries, setEntries] = useState<CompareEntry[]>([]);
  const [rookie, setRookie] = useState(false);
  const [failed, setFailed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [metric, setMetric] = useState<'impact_score' | 'ppg' | 'apg' | 'rpg' | 'bpg' | 'ts_pct'>('impact_score');
  const [alignMode, setAlignMode] = useState<'career' | 'offset' | 'age'>('career');
  const [showCareer, setShowCareer] = useState(false);
  const alignment = !showCareer && alignMode === 'career' ? 'offset' : alignMode;
  const [search, setSearch] = useState('');
  const [searchResults, setSearchResults] = useState<PlayerRow[]>([]);
  const lineup = prime ? primePlayers : entries.map(entry => entry.player);

  useEffect(() => {
    if (prime) return;
    setFailed(false);
    if (selectedIds.length === 0) {
      setEntries([]);
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    api
      .comparePlayers(selectedIds, model, rookie)
      .then((res) => {
        if (active) setEntries(res.players);
      })
      .catch(() => { if (active) setFailed(true); })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedIds, model, rookie, prime]);

  useEffect(() => {
    setSearchResults([]);
    if (!search.trim()) return;
    let active = true;
    const timer = setTimeout(() => {
      api
        .getPlayers({ search, pool: prime ? 'prime' : 'mixed', limit: 6 })
        .then((res) => { if (active) setSearchResults(res.items); })
        .catch(() => {});
    }, 150);
    return () => { active = false; clearTimeout(timer); };
  }, [search, prime]);

  const addPlayer = (player: PlayerRow) => {
    if (prime ? primePlayers.some(row => row.player_id === player.player_id) : selectedIds.includes(player.player_id)) return;
    if (prime) onPrimeChange([...primePlayers, player]);
    else setSelectedIds([...selectedIds.slice(0, 2), player.player_id]);
    setSearch('');
    setSearchResults([]);
  };

  const removePlayer = (pid: string) => {
    if (prime) onPrimeChange(primePlayers.filter(player => player.player_id !== pid));
    else setSelectedIds((prev) => prev.filter((id) => id !== pid));
  };

  const lineData = useMemo(() => {
    if (entries.length === 0) return [];
    const series = entries.map(entry => {
      const actual = showCareer ? actualPoints(entry.projection, entry.career) : [];
      const forecast = showCareer ? forecastPoints(entry.projection, actual) : entry.projection.projection;
      const careerKey = careerAlignment(actual, entry.projection.current_season);
      const byKey = (points: ProjectionPoint[]) => new Map(points.map(point => [
        alignment === 'career' ? careerKey(point) : alignmentKey(point, entry.projection, alignment), point]));
      return { actual: byKey(actual), forecast: byKey(forecast) };
    });
    const keys = new Set(series.flatMap(({ actual, forecast }) => [...actual.keys(), ...forecast.keys()]));
    const value = (point?: ProjectionPoint) => {
      const val = point?.metrics[metric]?.median;
      return val == null ? null : metric === 'ts_pct' ? Number((val * 100).toFixed(1)) : val;
    };
    return [...keys].sort((a, b) => a - b).map(key => {
      const row: Record<string, any> = {
        xLabel: alignment === 'offset' ? `${key > 0 ? '+' : ''}${key}y` : String(key),
        points: [], actual: [],
      };
      series.forEach((data, i) => {
        const point = data.forecast.get(key);
        const observed = data.actual.get(key);
        row.points.push(point);
        row.actual.push(observed);
        row[`p${i}`] = value(point);
        row[`a${i}`] = value(observed);
      });
      return row;
    });
  }, [entries, metric, alignment, showCareer]);

  const radarData = useMemo(() => {
    const firstDna = entries.find((e) => e.dna)?.dna;
    if (!firstDna) return [];
    return Object.keys(firstDna.scores).map((dim) => {
      const row: Record<string, any> = {
        dim: t(firstDna.dim_labels[dim]?.en || dim, firstDna.dim_labels[dim]?.zh || dim),
      };
      entries.forEach((e, i) => {
        row[`p${i}`] = e.dna?.scores?.[dim] ?? 50;
      });
      return row;
    });
  }, [entries, lang]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-black text-white flex items-center gap-2">
            <GitCompare className="w-5 h-5 text-amber-400" />
            {t('Side-by-Side Player Comparison Arena', '多球员横向对比竞技场')}
          </h1>
          <Explanation label={t('Compare', '横向对比')} className="block text-xs text-slate-400 mt-0.5">
            {t(
              'Overlay up to 3 players’ 10-year ML projections, Playstyle DNA radars, and Career Tier probabilities.',
              '同时叠加最多 3 名球员的 10 年机器学习发展预测、10 维球风雷达与生涯层级概率。'
            )}
          </Explanation>
        </div>
        <div className="flex flex-wrap gap-1.5">
          <div className="flex rounded-lg border border-slate-700 bg-slate-900 p-0.5">
            {[false, true].map(mode => (
              <button key={String(mode)} type="button" aria-pressed={mode === prime}
                onClick={() => { setSearch(''); setSearchResults([]); onPrimeMode(mode); }}
                className={`px-3 py-1 rounded-md text-xs font-bold cursor-pointer ${prime === mode
                  ? 'bg-slate-800 text-[var(--lab-focus)]' : 'text-slate-400 hover:text-white'}`}>
                {mode ? t('Prime', '巅峰') : t('Projections', '预测')}
              </button>
            ))}
          </div>
          {!prime && PRESETS.map((pr) => (
            <button
              key={pr.en}
              onClick={() => {
                setRookie(!!pr.rookie);
                setSelectedIds(pr.ids);
              }}
              className="px-2.5 py-1.5 rounded-lg border border-slate-700 bg-slate-900 hover:border-amber-400 text-[11px] font-semibold text-slate-200 cursor-pointer"
            >
              {t(pr.en, pr.zh)}
            </button>
          ))}
        </div>
      </div>

      {/* Player Selector Bar */}
      <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-4 flex flex-wrap items-center gap-3">
        {prime ? <span className="font-semibold text-sm text-amber-300">{t('Prime', '巅峰')} · {primePlayers.length}/3</span> : <ModelPicker />}
        {!prime && onReview && <AgentReviewButton disabled={loading || failed || !entries.length}
          onClick={() => onReview({ source: 'compare', title: entries.map((entry) => entry.player.full_name).join(' · '),
            evidence: { requested_model: model, rookie, metric, alignment, players: entries } })} />}
        {!prime && <label className="flex items-center gap-2 text-xs text-slate-200 cursor-pointer">
          <input type="checkbox" className="accent-amber-400" checked={rookie}
            onChange={(event) => setRookie(event.target.checked)} />
          {t('Rookie seasons', '新秀赛季')}
        </label>}
        {lineup.map((player, i) => (
          <div
            key={player.player_id}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl border bg-slate-900/80"
            style={{ borderColor: COLORS[i] }}
          >
            <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: COLORS[i] }} />
            <PlayerAvatar playerId={player.player_id} src={player.headshot_url} name={player.full_name} size={24} />
            <button
              disabled={!prime && (loading || failed)}
              onClick={() => onSelectPlayer(player.player_id, !prime && rookie)}
              className="text-xs font-bold text-white hover:underline cursor-pointer"
            >
              {player.full_name}
            </button>
            <button
              onClick={() => removePlayer(player.player_id)}
              className="text-slate-400 hover:text-rose-400 cursor-pointer ml-1"
              aria-label={t(`Remove ${player.full_name}`, `移除 ${player.full_name}`)}
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        ))}

        {(prime ? primePlayers : selectedIds).length < 3 && (
          <div className="relative flex-1 min-w-[200px]">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t('Add player to compare...', '搜索添加球员加入对比...')}
              className="w-full pl-8 pr-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white focus:outline-none focus:border-amber-400"
            />
            {searchResults.length > 0 && (
              <div className="absolute z-30 left-0 right-0 mt-1 rounded-xl border border-slate-700 bg-[#0d1526] shadow-2xl overflow-hidden">
                {searchResults.map((r) => (
                  <button
                    key={r.player_id}
                    disabled={lineup.some(player => player.player_id === r.player_id)}
                    onClick={() => addPlayer(r)}
                    className="w-full flex items-center justify-between px-3 py-2 hover:bg-slate-800 text-xs cursor-pointer"
                  >
                    <span className="flex items-center gap-2 min-w-0 text-left font-semibold text-white">
                      <Plus className="w-3 h-3 text-amber-400 shrink-0" />
                      <PlayerAvatar playerId={r.player_id} src={r.headshot_url} name={r.full_name} size={28} />
                      {r.full_name}
                    </span>
                    <span className="text-slate-400 font-mono shrink-0 ml-2">{r.season_label}</span>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {prime ? (
        primePlayers.length ? <PrimeStats players={primePlayers} /> :
          <p role="status" className="text-sm text-slate-300">{t('Search for current or historical players to compare their best recorded seasons.', '搜索现役或历史球员，对比各自的巅峰赛季。')}</p>
      ) : loading ? (
        <SkeletonLoader label={t('Loading side-by-side comparison...', '正在加载对比数据...')} />
      ) : failed ? (
        <p role="status" className="text-sm text-amber-300">{rookie
          ? t('Rookie comparison unavailable. Switch to latest seasons or try another lineup.', '暂无可用的新秀赛季对比，请切换至最新赛季或更换球员。')
          : t('Comparison unavailable. Try another lineup.', '暂时无法对比，请更换球员。')}</p>
      ) : (
        <>
          {/* Projection Overlay Chart */}
          <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-bold text-white">
                {showCareer ? t('Full career comparison', '完整生涯对比') : t('Projected Trajectory Overlay', '未来预测曲线叠加')}
                <InfoTip term="forecast_age" />
                {rookie && <span className="ml-2 text-xs text-cyan-300">{t('Rookies · today’s model', '新秀赛季 · 当前模型')}</span>}
                {metric === 'impact_score' && <InfoTip term="impact_score" />}
                {metric === 'bpg' && <InfoTip term="bpg" />}
                {metric === 'ts_pct' && <InfoTip term="ts_pct" />}
              </h2>
              <div className="flex flex-wrap items-center gap-2">
                <CareerToggle value={showCareer} onChange={value => { setShowCareer(value); if (value) setAlignMode('career'); }} />
                <div className="flex rounded-lg bg-slate-900 p-0.5 border border-slate-800 text-[11px]">
                  {showCareer && <button type="button" onClick={() => setAlignMode('career')} aria-pressed={alignment === 'career'}
                    className={`px-2.5 py-1 rounded cursor-pointer ${alignment === 'career' ? 'bg-cyan-500/25 text-cyan-300 font-bold' : 'text-slate-400'}`}>
                    {t('By career season', '按生涯赛季')}
                  </button>}
                  <button
                    onClick={() => setAlignMode('offset')}
                    aria-pressed={alignment === 'offset'}
                    className={`px-2.5 py-1 rounded cursor-pointer ${alignment === 'offset' ? 'bg-cyan-500/25 text-cyan-300 font-bold' : 'text-slate-400'}`}
                  >
                    {showCareer ? t('By anchor season', '按基准赛季') : t('By Horizon (+1..+10y)', '按预测年份 (+1..10年)')}
                  </button>
                  <button
                    onClick={() => setAlignMode('age')}
                    aria-pressed={alignment === 'age'}
                    className={`px-2.5 py-1 rounded cursor-pointer ${alignment === 'age' ? 'bg-cyan-500/25 text-cyan-300 font-bold' : 'text-slate-400'}`}
                  >
                    {t('By Age', '按年龄对齐')}
                  </button>
                </div>

                <div className="flex flex-wrap gap-1">
                  {(['impact_score', 'ppg', 'rpg', 'apg', 'bpg', 'ts_pct'] as const).map((m) => (
                    <button
                      key={m}
                      onClick={() => setMetric(m)}
                      aria-pressed={metric === m}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold cursor-pointer ${
                        metric === m ? 'bg-amber-500 text-slate-950' : 'bg-slate-800 text-slate-300'
                      }`}
                    >
                      {m === 'impact_score' ? t('Impact', '影响力') : m === 'ts_pct' ? 'TS%' : m.toUpperCase()}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {showCareer && alignment === 'career' && <Explanation label={t('Career season alignment', '生涯赛季对齐')}>
              {t('Season 1 is each player’s first available NBA season. Missing seasons and records before 1990 are not invented; forecasts continue from their own baseline.', '第 1 季为每位球员首个可用 NBA 赛季。不虚构缺失赛季或 1990 年前记录；预测从各自基准赛季继续。')}
            </Explanation>}
            <div className="w-full h-[300px]">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={lineData} margin={{ top: 10, right: 16, left: -4, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--lab-chart-grid)" />
                  <XAxis dataKey="xLabel" tickFormatter={value => alignment === 'career' ? t(`S${value}`, `第${value}季`) : value} tick={{ fill: 'var(--lab-chart-axis)', fontSize: 11 }} stroke="var(--lab-chart-grid)" />
                  <YAxis tick={{ fill: 'var(--lab-chart-axis)', fontSize: 11 }} stroke="var(--lab-chart-grid)"
                    tickFormatter={(value) => metric === 'ts_pct' ? `${value}%` : String(value)} />
                  <Tooltip content={({ active, payload, label }) => {
                    if (!active || !payload?.length) return null;
                    const points = payload[0].payload.points as Array<ProjectionPoint | undefined>;
                    const actual = payload[0].payload.actual as Array<ProjectionPoint | undefined>;
                    const format = (value: number) => metric === 'ts_pct'
                      ? `${(value * 100).toFixed(1)}%`
                      : `${metric === 'impact_score' && value >= 0 ? '+' : ''}${value.toFixed(metric === 'bpg' ? 2 : 1)}`;
                    const title = alignment === 'career' ? t(`Career season ${label}`, `生涯第 ${label} 季`)
                      : alignment === 'age' ? t(`Age ${label}`, `${label} 岁`) : t(`Horizon ${label}`, `预测跨度 ${String(label).replace('y', '年')}`);
                    return (
                      <ChartTooltipCard title={title}>
                        {entries.map((entry, idx) => {
                          const point = points[idx];
                          const observed = actual[idx];
                          const band = point?.metrics[metric];
                          const actualBand = observed?.metrics[metric];
                          const season = observed ?? point;
                          if (!season || (!actualBand && !band)) return null;
                          return (
                            <div key={entry.player.player_id} className="chart-tooltip-group space-y-1">
                              <div className="font-semibold flex items-center gap-1.5">
                                <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: COLORS[idx] }} />
                                {entry.player.full_name}
                              </div>
                              <div className="text-[11px] text-slate-400">{season.season_label} · {t(`Age ${season.age}`, `${season.age} 岁`)}</div>
                              {point?.is_projected && observed && point.season !== observed.season && <div className="text-[11px] text-slate-400">{t('Forecast', '预测')} · {point.season_label} · {t(`Age ${point.age}`, `${point.age} 岁`)}</div>}
                              {actualBand && <TooltipValues rows={[{ label: t('Actual', '实际'), value: format(actualBand.median), color: COLORS[idx] }]} />}
                              {point?.is_projected && band && <ProjectionBandDetails band={band} survival={point.survival_rate} format={format} />}
                            </div>
                          );
                        })}
                      </ChartTooltipCard>
                    );
                  }} />
                  <Legend />
                  {showCareer && entries.map((e, i) => (
                    <Line key={`${e.player.player_id}-actual`} type="monotone" dataKey={`a${i}`}
                      name={`${e.player.full_name} · ${t('Actual', '实际')}`} stroke={COLORS[i]}
                      strokeWidth={2.8} dot={{ r: 3, fill: COLORS[i] }} isAnimationActive={false} />
                  ))}
                  {entries.map((e, i) => (
                    <Line
                      key={e.player.player_id}
                      type="monotone"
                      dataKey={`p${i}`}
                      name={showCareer ? `${e.player.full_name} · ${t('Forecast', '预测')}` : e.player.full_name}
                      stroke={COLORS[i]}
                      strokeWidth={2.8}
                      strokeDasharray={showCareer ? '5 3' : undefined}
                      dot={{ r: 3.5, fill: COLORS[i] }}
                      connectNulls
                      isAnimationActive={false}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Radar Overlay + Snapshot Cards */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-6 rounded-2xl border border-slate-800 bg-[#0c1322] p-5">
              <h3 className="text-sm font-bold text-white mb-2">
                {rookie ? t('Career DNA · not rookie-only', '生涯球风 DNA · 不限新秀赛季')
                  : t('10D Playstyle DNA Radar Overlay', '10 维球风 DNA 叠加对比')}
              </h3>
              <div className="w-full h-[340px]">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={radarData}>
                    <PolarGrid stroke="var(--lab-chart-grid)" />
                    <PolarAngleAxis dataKey="dim" tick={{ fill: 'var(--lab-chart-axis)', fontSize: 10.5 }} />
                    <PolarRadiusAxis domain={[0, 100]} tick={{ fill: 'var(--lab-chart-axis)', fontSize: 9 }} />
                    {entries.map((e, i) => (
                      <Radar
                        key={e.player.player_id}
                        name={e.player.full_name}
                        dataKey={`p${i}`}
                        stroke={COLORS[i]}
                        fill={COLORS[i]}
                        fillOpacity={0.18}
                        strokeWidth={2.4}
                        animationDuration={450}
                      />
                    ))}
                    <Legend />
                    <Tooltip content={(props) => <SeriesTooltip {...props} />} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="lg:col-span-6 space-y-3">
              {entries.map((e, i) => (
                <div
                  key={e.player.player_id}
                  className="lift-card rounded-2xl border bg-[#0c1322] p-4 space-y-3"
                  style={{ borderColor: `${COLORS[i]}66` }}
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <PlayerAvatar playerId={e.player.player_id} src={e.player.headshot_url} name={e.player.full_name} size={44} rounded="2xl" />
                      <div>
                        <div className="font-bold text-white text-sm flex flex-wrap items-center gap-2">
                          {e.player.full_name}
                          <NbaTierBadge tier={e.projection.nba_tier} />
                        </div>
                        <div className="text-[11px] text-slate-400">
                          {e.player.position} · {e.latest_season.season_label} · {t(`Age ${e.latest_season.age}`, `${e.latest_season.age}岁`)}
                          {e.player.draft_pick ? ` · #${e.player.draft_pick} Pick` : ''}
                        </div>
                        {(e.player.height_in || e.player.weight_lbs) && <div className="text-[11px] text-slate-400">{length(e.player.height_in)} / {weight(e.player.weight_lbs)}</div>}
                      </div>
                    </div>
                    <div className="text-right tabular-nums">
                      <div className="text-[10px] text-slate-400">{t('Peak Impact', '预测巅峰')}</div>
                      <div className="text-lg font-black font-mono" style={{ color: COLORS[i] }}>
                        {e.projection.projection.length ? `${e.projection.peak_impact_projected >= 0 ? '+' : ''}${e.projection.peak_impact_projected.toFixed(1)}` : '—'}
                      </div>
                    </div>
                  </div>
                  <ShotProfile projection={e.projection} compact />
                  <div className="grid grid-cols-5 gap-1.5 text-center bg-slate-900/70 rounded-xl p-2 text-xs tabular-nums">
                    <div><div className="text-[10px] text-slate-400">PPG</div><div className="font-bold">{Number(e.latest_season.ppg).toFixed(1)}</div></div>
                    <div><div className="text-[10px] text-slate-400">RPG</div><div className="font-bold">{Number(e.latest_season.rpg).toFixed(1)}</div></div>
                    <div><div className="text-[10px] text-slate-400">APG</div><div className="font-bold">{Number(e.latest_season.apg).toFixed(1)}</div></div>
                    <div><div className="text-[10px] text-slate-400">TS%</div><div className="font-bold">{(Number(e.latest_season.ts_pct) * 100).toFixed(1)}%</div></div>
                    <div><div className="text-[10px] text-slate-400">MPG</div><div className="font-bold">{Number(e.latest_season.mpg).toFixed(1)}</div></div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
