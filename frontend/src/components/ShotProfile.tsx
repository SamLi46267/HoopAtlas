import { Explanation } from './InfoTip';
import { useState } from 'react';
import { Crosshair } from 'lucide-react';
import type { Profile, ProjectionResponse } from '../types';
import { useLang } from '../i18n/LanguageContext';
import { ModelMix } from './ForecastSettings';
import { useMeasurements } from './MeasurementSettings';
import { KM_PER_MILE } from '../api/measurements';

const regions = [
  ['rim', 'At rim · <4 ft', '篮下 · 4 英尺内', 'M136 40a24 24 0 1 0 48 0a24 24 0 1 0-48 0'],
  ['paint', 'Other paint', '其余禁区', 'M112 8h96v114h-96Z M136 40a24 24 0 1 0 48 0a24 24 0 1 0-48 0'],
  ['mid', 'Mid-range', '中距离', 'M28 8H112V122H208V8H292V94A142.5 142.5 0 0 1 28 94Z'],
  ['corner', 'Corner 3', '底角三分', 'M10 8H28V94H10Z M292 8H310V94H292Z'],
  ['arc', 'Other 3', '其余三分', 'M10 94H28A142.5 142.5 0 0 0 292 94H310V212H10Z'],
] as const;
const pct = (value?: number | null) => value == null ? '—' : (value * 100).toFixed(1) + '%';
const fixed = (value?: number | null) => value == null ? '—' : value.toFixed(2);
const season = (year: number) => (year - 1) + '–' + String(year).slice(-2);

function Court({ stats }: { stats: Profile }) {
  const { t } = useLang();
  const { metric } = useMeasurements();
  const [selection, setSelection] = useState<string>('');
  if (!stats.attempts) return (
    <p className="rounded-xl p-4 bg-slate-900/60 text-sm text-slate-300">
      {t('No verified zone data. Three-point share of attempts: ', '暂无可靠的分区数据。三分出手占比：')}{pct(stats.three_par)}
    </p>
  );
  const zones = regions.map(([key, english, chinese, path]) => {
    const made = stats[`${key}_made`];
    const attempts = stats[`${key}_att`];
    return { key, name: key === 'rim' && metric ? t('At rim · <1.22 m', '篮下 · 1.22 米内') : t(english, chinese), path, made, attempts,
      share: attempts != null ? attempts / stats.attempts! : null,
      accuracy: attempts && made != null ? made / attempts : null };
  });
  const lead = zones.reduce((best, zone) => (zone.attempts ?? 0) > (best.attempts ?? 0) ? zone : best);
  const current = zones.find((zone) => zone.key === selection) ?? lead;
  const threes = (stats.corner_att ?? 0) + (stats.arc_att ?? 0);
  return (
    <div className="shot-grid">
      <div className="rounded-xl bg-slate-950/50 border border-slate-800 px-3 py-2 text-center">
        <svg viewBox="0 0 320 222" className="mx-auto w-full max-w-[320px]" aria-hidden="true">
          {zones.map((zone) => <path key={zone.key} d={zone.path} fillRule="evenodd"
            className="shot-zone" stroke="#94a3b8" strokeWidth="1"
            fill={current.key === zone.key ? '#fbbf24' : '#22d3ee'}
            fillOpacity={current.key === zone.key ? 0.8 : 0.06 + (zone.share ?? 0) * 1.1}
            onClick={() => setSelection(zone.key)} />)}
          <g fill="none" stroke="#f8fafc" strokeWidth="1.4" className="pointer-events-none">
            <path d="M142 33H178M160 33V36M124 122A36 36 0 0 0 196 122M112 70H106M208 70H214" />
            <path strokeDasharray="4 5" d="M124 122A36 36 0 0 1 196 122" opacity=".6" />
            <circle cx="160" cy="40" r="4.5" />
            <rect x="10" y="8" width="300" height="204" rx="1" />
          </g>
        </svg>
        <p className="text-xs font-semibold text-amber-300" aria-live="polite">
          {current.name} · {pct(current.accuracy)} {t('FG', '命中率')}
        </p>
      </div>
      <div className="space-y-1 min-w-0">
        <div className="shot-row text-[11px] text-slate-400">
          <span>{t('Shot zone', '出手区域')}</span><span>{t('M/A', '命中/出手')}</span>
          <span>{t('FG%', '命中率')}</span><span>{t('Share', '占比')}</span>
        </div>
        {zones.map((zone) => (
          <button type="button" className="shot-row rounded-lg text-xs font-semibold" key={zone.key}
            aria-pressed={zone.key === current.key} onClick={() => setSelection(zone.key)}>
            <span>{zone.name}</span>
            <span className="text-slate-300">{zone.made ?? '—'}/{zone.attempts ?? '—'}</span>
            <span>{pct(zone.accuracy)}</span><span className="text-cyan-300">{pct(zone.share)}</span>
            <span aria-hidden="true" className="shot-meter" style={{ transform: 'scaleX(' + (zone.share ?? 0) + ')' }} />
          </button>
        ))}
        <p className="pt-2 text-xs text-slate-300 leading-relaxed">
          {t('Most attempts: ', '出手最多：')}<b className="text-amber-300">{lead.name}</b>
          {' · '}{t('All threes', '全部三分')} {pct(threes / stats.attempts)}{' · '}
          {t('Mid-range', '中距离')} {pct(zones[2].share)}
        </p>
      </div>
    </div>
  );
}

function Indicators({ stats }: { stats: Profile }) {
  const { t } = useLang();
  const { metric } = useMeasurements();
  const distance = (value?: number | null) => fixed(value == null ? value : value * (metric ? KM_PER_MILE : 1));
  const move = (attempts?: number | null) => attempts == null || !stats.attempts ? '—' : pct(attempts / stats.attempts);
  const groups = [
    [t('Shot types · share of FGA', '出手类型 · 出手占比'), stats.attempts, [
      [t('Fadeaway', '后仰'), move(stats.fade)], [t('Pull-up', '急停跳投'), move(stats.pullup)],
      [t('Step-back', '后撤步'), move(stats.stepback)], [t('Hook', '勾手'), move(stats.hook)],
    ]],
    [t('Creation & contact', '进攻与身体接触'), stats.drive_games, [
      [t('Post-ups · possessions', '背打 · 回合数'), stats.post_plays ?? '—'],
      [t('Post share / PPP', '背打占比 / 每回合得分'), pct(stats.post_share) + ' / ' + fixed(stats.post_ppp)],
      [t('Drives / 36', '突破 / 36 分钟'), fixed(stats.drives36)], [t('Fouls per drive', '突破造犯规率'), pct(stats.drive_foul_rate)],
      [t('FTA / FGA · proxy', '罚球出手比 · 代理指标'), fixed(stats.ftr)],
    ]],
    [t('Movement · offense / defense', '跑动 · 进攻 / 防守'), stats.speed_games, [
      [metric ? t('Speed · km/h', '速度 · 千米/时') : t('Speed · mph', '速度 · 英里/时'), distance(stats.speed_off) + ' / ' + distance(stats.speed_def)],
      [metric ? t('km / 36', '千米 / 36 分钟') : t('Miles / 36', '英里 / 36 分钟'), distance(stats.miles_off36) + ' / ' + distance(stats.miles_def36)],
    ]],
    [t('Activity per 36', '每 36 分钟活动'), stats.hustle_games, [
      [t('Contests', '干扰投篮'), fixed(stats.contests36)], [t('Deflections', '破坏传球'), fixed(stats.deflections36)],
      [t('Loose balls recovered', '获得地板球'), fixed(stats.loose36)],
    ]],
    [t('Advanced stats', '进阶数据'), stats.advanced_games, [
      [t('Usage', '使用率'), pct(stats.usage)], [t('Assist / rebound rate', '助攻率 / 篮板率'), pct(stats.ast_pct) + ' / ' + pct(stats.reb_pct)],
      [t('Off / def rating', '进攻 / 防守效率'), fixed(stats.off_rating) + ' / ' + fixed(stats.def_rating)],
      [t('Pace / PIE', '节奏 / 球员贡献率'), fixed(stats.pace) + ' / ' + pct(stats.pie)],
    ]],
  ] as const;
  return (
    <div className="indicator-grid">
      {groups.map(([name, sample, rows]) => (
        <div key={name} className="border-t border-slate-700/70 pt-3 space-y-2">
          <div className="text-xs font-bold text-cyan-300">{name}{sample != null && <span className="text-slate-400"> · {sample}</span>}</div>
          {rows.map(([label, value]) => (
            <div key={label} className="flex justify-between gap-2 text-xs text-slate-400">
              <span>{label}</span><span className="font-semibold text-slate-100">{value}</span>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

export function ShotProfile({ projection, compact = false }: { projection: ProjectionResponse; compact?: boolean }) {
  const { t } = useLang();
  const [selected, setSelected] = useState(projection.current_season);
  const stats = projection.profiles?.find((entry) => entry.season === selected);
  if (!stats) return null;
  const content = (
    <div className="shot-panel space-y-4 tabular-nums">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <h3 className="text-white text-sm font-bold flex items-center gap-2">
          <Crosshair className="w-4 h-4 text-amber-400" />{t('Scoring profile & movement', '得分习惯与跑动')}
        </h3>
        <select className="model-select ml-auto" aria-label={t('Profile season', '球探数据赛季')} value={selected}
          onChange={(event) => setSelected(Number(event.target.value))}>
          {projection.profiles?.slice().reverse().map(({ season: year }) => <option key={year} value={year}>{season(year)}</option>)}
        </select>
        <Explanation label={t('Tracking data', '追踪数据')} className="block text-xs text-slate-400 leading-relaxed">
        {t('— means unavailable. Movement and activity describe workload, not willingness or stamina. No verified acceleration or pump-fake counts. Season selection changes this profile only.',
        '— 表示无可靠数据。跑动与活动反映负荷，不能衡量意愿或体能。暂无可靠的加速度或假投次数。赛季切换仅影响本档案。')}
        </Explanation>
      </div>
      <div className="flex flex-wrap gap-2 text-xs text-slate-300">
        <span>{t(`${stats.gp} games`, `${stats.gp} 场`)}</span>
        {stats.attempts != null && <span>· {t(`${stats.attempts} shots`, `${stats.attempts} 次出手`)}</span>}
        {stats.speed_games != null && <span className="text-cyan-300">· {t(`${stats.speed_games} tracked games`, `追踪 ${stats.speed_games} 场`)}</span>}
        {stats.season === 2027 && <span className="text-amber-300">· {t('Season in progress', '赛季进行中')}</span>}
        {stats.collected && <span className="text-slate-400">· {t('Collected', '采集于')} {stats.collected}</span>}
      </div>
      <div key={selected} className="profile-in space-y-4">
        <Court stats={stats} />
        <Indicators stats={stats} />
        {projection.left_censored && <p className="text-xs text-amber-300">{t('Pre-1990 career history excluded.', '不含 1990 年前的生涯记录。')}</p>}
        {stats.note && <a className="block text-xs text-cyan-300 underline underline-offset-4" href={stats.note.url} target="_blank" rel="noreferrer">
          {stats.note.date} · {t(stats.note.en, stats.note.zh)} {t('Interview only · not scored', '仅为采访记录 · 不计分')}
        </a>}
      </div>
      {compact && <ModelMix projection={projection} metric="impact_score" />}
    </div>
  );
  return compact ? (
    <details className="rounded-xl bg-slate-900/60 text-xs p-3">
      <summary className="cursor-pointer text-cyan-300 font-medium">
        {t('Shot profile & model details', '出手档案与模型详情')} · {t('3PA share', '三分占比')} {pct(stats.three_par)}
      </summary>
      <div className="pt-4">{content}</div>
    </details>
  ) : <section className="rounded-2xl border border-slate-800 bg-[#0c1322] p-4 sm:p-5">{content}</section>;
}
