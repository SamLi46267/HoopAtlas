import { useEffect, useState } from 'react';
import { ArrowUpDown, BadgeCheck, GitCompare, Search, Sparkles, TrendingUp, X } from 'lucide-react';
import { api } from '../api/client';
import type { PlayerPool, PlayerRow, SummaryStats } from '../types';
import { useLang } from '../i18n/LanguageContext';
import { PlayerAvatar } from '../components/PlayerAvatar';
import { NbaTierBadge } from '../components/NbaTierBadge';
import { Explanation, InfoTip } from '../components/InfoTip';
import { SkeletonLoader } from '../components/SkeletonLoader';
import { TableScroll } from '../components/TableScroll';

interface ExplorerPageProps {
  onSelectPlayer: (playerId: string, rookie?: boolean) => void;
  summary: SummaryStats | null;
  primePlayers: PlayerRow[];
  onPrimeChange: (players: PlayerRow[]) => void;
  onComparePrime: () => void;
}

const PAGE_SIZE = 25;

const FEATURED = [
  { id: '5142718', name: 'AJ Dybantsa', tag_en: '2026 #1 Rookie', tag_zh: '2026 状元新秀', accent: 'from-amber-500/20 to-orange-500/5 border-amber-500/40' },
  { id: '5104157', name: 'Victor Wembanyama', tag_en: 'Generational Big', tag_zh: '划时代怪兽', accent: 'from-cyan-500/20 to-sky-500/5 border-cyan-500/35' },
  { id: '3945274', name: 'Luka Doncic', tag_en: 'Offensive Engine', tag_zh: '持球大核', accent: 'from-indigo-500/20 to-purple-500/5 border-indigo-500/35' },
  { id: '1966', name: 'LeBron James', tag_en: '2003–27 Icon', tag_zh: '跨时代传奇', accent: 'from-emerald-500/20 to-teal-500/5 border-emerald-500/35' },
  { id: '3975', name: 'Stephen Curry', tag_en: 'Gravity Goat', tag_zh: '空间天花板', accent: 'from-rose-500/20 to-amber-500/5 border-rose-500/35' },
];

export function ExplorerPage({ onSelectPlayer, summary, primePlayers, onPrimeChange, onComparePrime }: ExplorerPageProps) {
  const { t } = useLang();
  const [search, setSearch] = useState('');
  const [pool, setPool] = useState<Exclude<PlayerPool, 'mixed'>>('current');
  const [season, setSeason] = useState<string>('');
  const [posGroup, setPosGroup] = useState<string>('');
  const [stableOnly, setStableOnly] = useState<boolean>(false);
  const [rookiesOnly, setRookiesOnly] = useState(false);
  const [sortBy, setSortBy] = useState<string>('impact_score');
  const [order, setOrder] = useState<'asc' | 'desc'>('desc');
  const [page, setPage] = useState<number>(1);
  const [rows, setRows] = useState<PlayerRow[]>([]);
  const [total, setTotal] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(true);
  const [failed, setFailed] = useState(false);
  const prime = pool !== 'current' && !season && !rookiesOnly;
  const comparing = pool === 'prime' && prime;
  const showPrime = (year: number) => prime || (season === 'mixed' && year < endYear);
  const picked = (id: string) => primePlayers.some(player => player.player_id === id);
  const removePrime = (id: string) => onPrimeChange(primePlayers.filter(player => player.player_id !== id));

  useEffect(() => {
    let active = true;
    const timer = setTimeout(async () => {
      setLoading(true);
      setFailed(false);
      try {
        const res = await api.getPlayers({
          search,
          pool: pool === 'prime' && (season === 'mixed' || season === 'latest') ? 'mixed' : pool,
          prime: prime || season === 'mixed',
          season: Number(season) || null,
          pos_group: posGroup || undefined,
          stable_starters_only: stableOnly,
          rookies_only: rookiesOnly,
          sort_by: sortBy,
          order,
          page,
          limit: PAGE_SIZE,
        });
        if (active) {
          setRows(res.items);
          setTotal(res.total);
        }
      } catch (e) {
        console.error(e);
        if (active) {
          setFailed(true);
          setRows([]);
          setTotal(0);
        }
      } finally {
        if (active) setLoading(false);
      }
    }, 180);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [search, pool, prime, season, posGroup, stableOnly, rookiesOnly, sortBy, order, page]);

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setOrder((o) => (o === 'desc' ? 'asc' : 'desc'));
    } else {
      setSortBy(col);
      setOrder('desc');
    }
    setPage(1);
  };

  const endYear = summary?.seasons_max ?? 2027;
  const seasonCount = endYear - (summary?.seasons_min ?? 1991) + 1;
  const seasonOptions = Array.from({ length: seasonCount }, (_, index) => endYear - index)
    .filter(year => pool !== 'historical' || year < endYear);
  const pools = { current: t('Current', '现役'), historical: t('Historical', '历史'), prime: t('Prime', '巅峰') };
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const firstPage = Math.max(1, Math.min(page - 2, totalPages - 4));
  const pageNumbers = Array.from({ length: Math.min(5, totalPages) }, (_, index) => firstPage + index);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <div className="section-label">{t('Scouting database', '球探数据库')} · {summary?.season_range.replace(' to ', t(' to ', ' 至 ')) ?? '1990–91'}</div>
          <h1 className="mt-1 text-2xl sm:text-3xl font-black text-white">{t('Player Explorer', '球员探索')}</h1>
          <Explanation label={t('Player Explorer', '球员探索')} className="block text-sm text-slate-400 mt-1">{t('Search, filter and open any player’s career projection.', '搜索、筛选并打开任意球员的生涯预测。')}</Explanation>
        </div>
        <span className="text-xs font-semibold text-cyan-300 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5">
          {import.meta.env.MODE === 'pages' ? t('Available NBA roster', '可用 NBA 球员') : t('Local scouting data', '本地球探数据')}
        </span>
      </div>
      {/* Hero Stats Banner */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div className="stat-card rounded-xl border border-slate-800 bg-[#0c1322] p-4">
          <div className="text-[11px] uppercase tracking-wider text-slate-400">
            {t('Player-Seasons', '球员赛季记录')}
          </div>
          <div className="text-2xl font-black tabular-nums text-white mt-1">
            {summary ? summary.total_player_seasons.toLocaleString() : '—'}
          </div>
          <Explanation label={t('Player-seasons', '球员赛季记录')} className="block text-xs text-amber-400 mt-0.5">{summary?.season_range.replace(' to ', t(' to ', ' 至 ')) || '—'}</Explanation>
        </div>
        <div className="stat-card rounded-xl border border-slate-800 bg-[#0c1322] p-4">
          <div className="text-[11px] uppercase tracking-wider text-slate-400">
            {t('Unique Players', '收录球员总数')}
          </div>
          <div className="text-2xl font-black tabular-nums text-white mt-1">
            {summary ? summary.total_players.toLocaleString() : '—'}
          </div>
          <Explanation label={t('Unique players', '收录球员总数')} className="block text-xs text-cyan-400 mt-0.5">{t(`${seasonCount} NBA Seasons`, `跨越 ${seasonCount} 个赛季`)}</Explanation>
        </div>
        <div className="stat-card rounded-xl border border-slate-800 bg-[#0c1322] p-4">
          <div className="text-[11px] uppercase tracking-wider text-slate-400">
            {t('Stable Starters Pool', '稳定首发匹配池')}
            <InfoTip term="stable_starters" />
          </div>
          <div className="text-2xl font-black tabular-nums text-emerald-400 mt-1">
            {summary ? summary.stable_starters.toLocaleString() : '—'}
          </div>
          <div className="inline-explanation text-xs text-slate-400 mt-0.5">{t('≥2 seasons, 26+ MPG', '≥2赛季场均26+分钟')}</div>
        </div>
        <div className="stat-card rounded-xl border border-slate-800 bg-[#0c1322] p-4">
          <div className="text-[11px] uppercase tracking-wider text-slate-400">
            {t('Active Starters (26–27)', '现役首发 (26–27)')}
          </div>
          <div className="text-2xl font-black tabular-nums text-amber-300 mt-1">
            {summary ? summary.active_starters.toLocaleString() : '—'}
          </div>
          <Explanation label={t('Active starters', '现役首发')} className="block text-xs text-slate-400 mt-0.5">{t('Includes top rookies', '含本季主力新秀')}</Explanation>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <div role="group" aria-label={t('Player pool', '球员范围')} className="flex rounded-xl border border-slate-700 bg-slate-900 p-1 text-sm font-semibold">
          {(Object.keys(pools) as (keyof typeof pools)[]).map(value => (
            <button key={value} type="button" aria-pressed={pool === value}
              onClick={() => {
                if (value === pool) return;
                setPool(value);
                if (value === 'prime' && rookiesOnly) {
                  setRookiesOnly(false);
                  setSortBy('impact_score');
                  setOrder('desc');
                }
                setSeason('');
                setPage(1);
                setLoading(true);
              }}
              className={`rounded-lg px-3 sm:px-5 py-2 cursor-pointer ${pool === value
                ? 'bg-slate-800 text-[var(--lab-focus)] shadow-sm'
                : 'text-slate-400 hover:text-white'}`}>
              {pools[value]}
            </button>
          ))}
        </div>
        <InfoTip term="player_pool" />
      </div>

      {/* Featured Quick-Jump Cards */}
      <div>
        <div className="flex items-center gap-2 mb-2.5 text-xs font-bold uppercase tracking-wider text-slate-400">
          <Sparkles className="w-3.5 h-3.5 text-amber-400" />
          <span>{pool === 'current' ? t('Featured Prospects & Benchmarks', '焦点新秀与历史标杆')
            : prime ? t('Prime seasons', '巅峰赛季') : t('Season previews', '赛季预览')}</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-3">
          {pool !== 'current' && loading ? FEATURED.map(card => (
            <div key={card.id} className="h-[86px] rounded-xl bg-slate-800 motion-safe:animate-pulse" aria-hidden="true" />
          )) : pool !== 'current' ? rows.slice(0, 5).map((row, index) => (
            <button key={row.player_id} type="button" onClick={() => onSelectPlayer(row.player_id, !!row.nba_tier.rookie)}
              className={`lift-card text-left rounded-xl border bg-gradient-to-br ${FEATURED[index].accent} p-3 cursor-pointer`}>
              <div className="flex items-center gap-2">
                <PlayerAvatar playerId={row.player_id} src={row.headshot_url} name={row.full_name} size={36} />
                <div className="min-w-0">
                  <div className="truncate text-sm font-bold text-white">{row.full_name}</div>
                  <div className="text-xs text-slate-300">
                    {showPrime(row.season) && <b className="text-amber-300">{t('Prime', '巅峰')} · </b>}
                    {row.season_label} · {row.team || 'NBA'}
                  </div>
                </div>
              </div>
              <div className="mt-2 flex justify-between gap-1 text-xs tabular-nums text-slate-300">
                <span><b className="text-white">{row.ppg.toFixed(1)}</b> {t('PTS', '分')}</span>
                <span><b className="text-white">{row.rpg.toFixed(1)}</b> {t('REB', '板')}</span>
                <span><b className="text-white">{row.apg.toFixed(1)}</b> {t('AST', '助')}</span>
              </div>
            </button>
          )) : FEATURED.map((f) => (
            <button
              key={f.id}
              onClick={() => onSelectPlayer(f.id)}
              className={`lift-card group text-left rounded-xl border bg-gradient-to-br ${f.accent} p-3 flex items-center gap-3 transition-all cursor-pointer`}
            >
              <PlayerAvatar
                playerId={f.id}
                src={`https://a.espncdn.com/i/headshots/nba/players/full/${f.id}.png`}
                name={f.name}
                size={44}
              />
              <div className="min-w-0">
                <div className="text-sm font-bold text-white leading-tight group-hover:text-amber-300 transition-colors">
                  {f.name}
                </div>
                <div className="text-xs text-slate-300 mt-0.5">{t(f.tag_en, f.tag_zh)}</div>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Filter Bar */}
      <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-4 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder={t('Search players…', '搜索球员…')}
            aria-label={t('Search NBA players', '搜索 NBA 球员')}
            className="w-full pl-9 pr-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-amber-500"
          />
        </div>

        <select
          value={season}
          aria-label={t('Filter season', '筛选赛季')}
          onChange={(e) => {
            setSeason(e.target.value);
            setLoading(true);
            setPage(1);
          }}
          className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-slate-200 cursor-pointer"
        >
          <option value="">{pool === 'current' ? t('Current season', '本赛季')
            : rookiesOnly ? t('All rookie years', '全部新秀赛季') : t('Prime season', '巅峰赛季')}</option>
          {pool === 'prime' && !rookiesOnly && <option value="mixed">{t('Current + historical primes', '现役本季 + 历史巅峰')}</option>}
          {pool !== 'current' && !rookiesOnly && <option value="latest">{t('Latest Season', '各球员最新赛季')}</option>}
          {seasonOptions.map((yr) => (
            <option key={yr} value={yr}>
              {yr - 1}-{String(yr).slice(-2)}
            </option>
          ))}
        </select>

        <select
          value={posGroup}
          aria-label={t('Filter position', '筛选位置')}
          onChange={(e) => {
            setPosGroup(e.target.value);
            setPage(1);
          }}
          className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-slate-200 cursor-pointer"
        >
          <option value="">{t('All Positions', '全部位置')}</option>
          <option value="G">{t('Guards (G)', '后卫 (G)')}</option>
          <option value="W">{t('Wings (W)', '锋线侧翼 (W)')}</option>
          <option value="B">{t('Bigs (B)', '内线 (B)')}</option>
        </select>

        <button type="button" aria-pressed={rookiesOnly} onClick={() => {
          if (season === 'latest' || season === 'mixed') setSeason('');
          setLoading(true);
          setRookiesOnly(!rookiesOnly);
          setSortBy(rookiesOnly ? 'impact_score' : 'rookie_tier');
          setOrder('desc');
          setPage(1);
        }} className={`rounded-xl border px-3 py-2 text-xs font-bold transition-colors cursor-pointer ${rookiesOnly
          ? 'bg-amber-400/10 border-amber-400/40 text-amber-300'
          : 'bg-slate-900 border-slate-700 text-slate-200 hover:border-amber-400/60'}`}>
          {t('Rookie ladder', '新秀分级榜')}
        </button>
        <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer select-none px-2">
          <input
            type="checkbox"
            checked={stableOnly}
            onChange={(e) => {
              setStableOnly(e.target.checked);
              setPage(1);
            }}
            className="accent-amber-400"
          />
          {t('Stable Starters Only', '仅看稳定首发')}
        </label>
      </div>

      {/* Table */}
      <div className="rounded-2xl border border-slate-800 bg-[#0c1322] overflow-hidden">
        {comparing && (
          <div className="flex flex-wrap items-center gap-2 p-3 border-b border-slate-800">
            <button type="button" onClick={onComparePrime}
              className="inline-flex items-center gap-2 rounded-lg bg-amber-400 px-3 py-2 text-xs font-bold text-slate-950 cursor-pointer hover:bg-amber-300 motion-safe:active:scale-95 transition">
              <GitCompare size={15} />{t('Compare primes', '巅峰对比')} · {primePlayers.length}/3
            </button>
            {primePlayers.map(player => (
              <button key={player.player_id} type="button" onClick={() => removePrime(player.player_id)}
                aria-label={t(`Remove ${player.full_name}`, `移除 ${player.full_name}`)}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-xs text-white hover:border-rose-400 cursor-pointer">
                {player.full_name} · {player.season_label}<X size={14} />
              </button>
            ))}
          </div>
        )}
        <TableScroll label={t('Player season statistics', '球员赛季数据')}>
          <table className="w-full min-w-[1060px] text-sm">
            <thead>
              <tr className="border-b border-slate-800 bg-slate-900/70 text-[11px] uppercase tracking-wider text-slate-400">
                <th className="text-left px-4 py-3">{t('Player', '球员')}</th>
                <th className="text-left px-2 py-3 whitespace-nowrap" aria-sort={sortBy !== 'rookie_tier' ? undefined : order === 'asc' ? 'ascending' : 'descending'}>
                  {rookiesOnly ? (
                    <button type="button" className="inline-flex items-center gap-1 cursor-pointer hover:text-amber-300" onClick={() => toggleSort('rookie_tier')}>
                      {t('Rookie tier', '新秀等级')}
                      <ArrowUpDown size={12} className={sortBy === 'rookie_tier' ? 'text-amber-400' : 'opacity-40'} />
                    </button>
                  ) : t('Tier', '等级')}
                </th>
                <th className="text-left px-2 py-3">{t('Season', '赛季')}</th>
                <th className="text-center px-2 py-3">{t('Pos', '位置')}</th>
                {[
                  { k: 'age', en: 'Age', zh: '年龄' },
                  { k: 'mpg', en: 'MPG', zh: '时间' },
                  { k: 'ppg', en: 'PPG', zh: '得分' },
                  { k: 'rpg', en: 'RPG', zh: '篮板' },
                  { k: 'apg', en: 'APG', zh: '助攻' },
                  { k: 'ts_pct', en: 'TS%', zh: '真实%' },
                  { k: 'impact_score', en: 'Impact', zh: '影响力' },
                ].map((col) => (
                  <th
                    key={col.k}
                    onClick={() => toggleSort(col.k)}
                    aria-sort={sortBy === col.k ? (order === 'asc' ? 'ascending' : 'descending') : 'none'}
                    className="text-right px-3 py-3 cursor-pointer hover:text-amber-300 select-none whitespace-nowrap"
                  >
                    <button type="button" className="inline-flex items-center gap-1 cursor-pointer">
                      {t(col.en, col.zh)}
                      <ArrowUpDown className={`w-3 h-3 ${sortBy === col.k ? 'text-amber-400' : 'opacity-40'}`} />
                    </button>
                    {col.k === 'ts_pct' && <InfoTip term="ts_pct" />}
                    {col.k === 'impact_score' && <InfoTip term="impact_score" />}
                  </th>
                ))}
                <th className="text-right px-4 py-3">{t('Action', '操作')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {loading ? (
                <tr>
                  <td colSpan={12} className="text-center py-10 text-slate-400">
                    <SkeletonLoader label={t('Loading player database...', '正在加载球员数据库...')} />
                  </td>
                </tr>
              ) : rows.length === 0 ? (
                <tr>
                  <td colSpan={12} className="text-center py-10 text-slate-400">
                    {failed ? t('Could not load players. Try again.', '球员数据加载失败，请重试。') : t('No players matched your filters.', '未找到符合条件的球员。')}
                  </td>
                </tr>
              ) : (
                rows.map((r) => (
                  <tr
                    key={`${r.player_id}-${r.season}`}
                    onClick={() => onSelectPlayer(r.player_id, !!r.nba_tier?.rookie)}
                    className="hover:bg-slate-800/45 transition-colors cursor-pointer"
                  >
                    <td className="px-4 py-2.5">
                      <div className="flex items-center gap-2.5 max-w-[290px]">
                        {comparing && <input type="checkbox" className="size-4 shrink-0 accent-amber-400 cursor-pointer disabled:opacity-30 disabled:cursor-not-allowed"
                          aria-label={t(`Compare ${r.full_name} in their prime`, `对比 ${r.full_name} 的巅峰赛季`)}
                          checked={picked(r.player_id)}
                          disabled={primePlayers.length >= 3 && !picked(r.player_id)}
                          onClick={event => event.stopPropagation()}
                          onChange={event => event.target.checked ? onPrimeChange([...primePlayers, r]) : removePrime(r.player_id)} />}
                        <PlayerAvatar playerId={r.player_id} src={r.headshot_url} name={r.full_name} size={32} />
                        <div className="min-w-0">
                          <div className="font-semibold text-white truncate flex items-center gap-1.5">
                            <span>{r.full_name}</span>
                            {r.is_stable_starter && (
                              <span title={t('Stable starter pool', '稳定首发匹配池')} className="text-emerald-300">
                                <BadgeCheck size={14} aria-label={t('Stable starter pool', '稳定首发匹配池')} />
                              </span>
                            )}
                          </div>
                          <div className="text-[11px] text-slate-400 truncate">
                            {r.team || 'NBA'} {r.archetype_en ? `· ${t(r.archetype_en, r.archetype_zh || r.archetype_en)}` : ''}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-2 py-2.5 min-w-[166px]"><NbaTierBadge tier={r.nba_tier} compact /></td>
                    <td className="px-2 py-2.5 text-xs tabular-nums whitespace-nowrap text-slate-300">
                      {r.season_label}
                      {showPrime(r.season) && <span className="block font-semibold text-amber-300">{t('Prime', '巅峰')}</span>}
                    </td>
                    <td className="px-2 py-2.5 text-center">
                      <span className="text-xs px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 font-semibold">
                        {r.position}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-300">{r.age}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-300">{r.mpg.toFixed(1)}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums font-semibold text-white">{r.ppg.toFixed(1)}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-300">{r.rpg.toFixed(1)}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-300">{r.apg.toFixed(1)}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-300">{(r.ts_pct * 100).toFixed(1)}%</td>
                    <td
                      className={`px-3 py-2.5 text-right tabular-nums font-bold ${
                        r.impact_score >= 4.5
                          ? 'text-amber-400'
                          : r.impact_score >= 1.8
                          ? 'text-emerald-400'
                          : r.impact_score >= 0
                          ? 'text-cyan-300'
                          : 'text-slate-400'
                      }`}
                    >
                      {r.impact_score >= 0 ? '+' : ''}
                      {r.impact_score.toFixed(1)}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <button type="button" onClick={(event) => { event.stopPropagation(); onSelectPlayer(r.player_id, !!r.nba_tier?.rookie); }}
                        aria-label={t(`Project ${r.full_name}`, `预测 ${r.full_name}`)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-amber-300 cursor-pointer">
                        <TrendingUp className="w-3.5 h-3.5" />
                        {t('Project', '预测')}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </TableScroll>

        {/* Pagination */}
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 border-t border-slate-800 text-xs text-slate-400">
          <span>
            {t(`Showing ${rows.length} of ${total} entries`, `当前显示 ${rows.length} / 共 ${total} 条`)}
          </span>
          <nav aria-label={t('Player results pages', '球员结果分页')} className="flex flex-wrap items-center gap-1 sm:gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-35 text-slate-200 cursor-pointer"
            >
              {t('Prev', '上一页')}
            </button>
            {pageNumbers.map((pageNumber) => (
              <button
                key={pageNumber}
                type="button"
                aria-current={pageNumber === page ? 'page' : undefined}
                aria-label={t(`Page ${pageNumber}`, `第 ${pageNumber} 页`)}
                onClick={() => setPage(pageNumber)}
                className={`min-w-8 px-1.5 py-1 rounded border tabular-nums transition-colors cursor-pointer ${pageNumber === page ? 'border-[var(--lab-focus)] text-[var(--lab-focus)] font-bold bg-slate-800' : 'border-transparent text-slate-300 hover:bg-slate-700'}`}
              >
                {pageNumber}
              </button>
            ))}
            <button
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
              className="px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-35 text-slate-200 cursor-pointer"
            >
              {t('Next', '下一页')}
            </button>
          </nav>
        </div>
      </div>
    </div>
  );
}
