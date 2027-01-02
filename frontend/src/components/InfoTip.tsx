import { useId, type ReactNode } from 'react';
import { CircleHelp } from 'lucide-react';
import { useLang } from '../i18n/LanguageContext';

export const TERMS = {
  forecast_age: [
    'Forecast age limit', '预测年龄上限',
    'Forecasts span up to ten seasons and stop after age 45. Actual career records and historical comparisons are preserved. Model tier probabilities retain their original calibration.',
    '预测最多覆盖十个赛季，45 岁之后停止。保留实际生涯记录和历史对比。模型层级概率保持原有校准。',
  ],
  player_pool: [
    'Player pool', '球员范围',
    'Current players have a record this season. Historical players last appeared earlier. Prime includes both groups. Each stat line comes from one recorded season: highest Impact Score, preferring seasons with at least 350 minutes. Ties favor more games, then the later season. Select up to three players to compare.',
    '现役球员在本赛季有记录，历史球员的最近记录早于本赛季。巅峰模式涵盖两组球员。每位球员的全部数据均来自同一真实赛季：优先选择出场至少 350 分钟且综合影响力最高的赛季。同分时先看出场场次，再选较近的赛季。最多可选择三人对比。'
  ],
  impact_score: [
    'Impact Score', '综合影响力',
    'HoopAtlas’s era-adjusted box-score index combines scoring, efficiency, assists, rebounds, defense, turnovers and playing time. Around 0 is calibrated to an average starter; +4.5 to All-Star level. It is an estimate, not official BPM.',
    'HoopAtlas 基于基础统计的时代校正指标，综合得分、效率、助攻、篮板、防守、失误与出场时间。约 0 代表平均首发，+4.5 约为全明星水平。它是估算指标，并非官方 BPM。',
  ],
  ts_pct: [
    'True Shooting (TS%)', '真实命中率 (TS%)',
    'Measures scoring efficiency across two-pointers, three-pointers and free throws: points ÷ (2 × (field goal attempts + 0.44 × free throw attempts)).',
    '综合两分、三分与罚球的得分效率：得分 ÷ [2 ×（投篮出手数 + 0.44 × 罚球出手数）]。',
  ],
  rts_pct: [
    'Relative TS (rTS%)', '相对真实命中率 (rTS%)',
    'Player TS% minus that season’s league TS% baseline, expressed in percentage points. Positive values mean above-baseline shooting efficiency.',
    '球员真实命中率减去当赛季联盟真实命中率基准，以百分点表示。正值代表投篮效率高于基准。',
  ],
  comps: [
    'CARMELO-style comps', 'CARMELO 历史相似球员',
    'Historical seasons with similar age, position, statistical profile and (for young players) draft pedigree. Their subsequent careers help estimate a development trajectory, not a guaranteed outcome.',
    '按年龄、位置、数据特征以及年轻球员的选秀信息匹配历史赛季，借助之后的生涯轨迹估计发展趋势，但不保证结果。',
  ],
  ape_index: [
    'Ape Index', '臂展差 (Ape Index)',
    'Wingspan minus height, shown in the selected measurement units. A positive value indicates extra reach relative to height, which can help on defense and finishing.',
    '臂展减去身高，以所选计量单位显示。正值表示相对身高拥有更长的覆盖范围，可能有利于防守和终结。',
  ],
  bpg: [
    'Blocks per game', '场均盖帽',
    'A blocked shot counts once. BPG is total blocks divided by games played. For sustained elite shot blockers, the blended forecasts also use blocks per 36 minutes and projected playing time.',
    '场均盖帽等于盖帽总数除以出场场次。对于持续表现突出的盖帽手，混合模型也会参考每 36 分钟盖帽数和预计上场时间。',
  ],
  stable_starters: [
    'Stable Starters Pool', '稳定首发匹配池',
    'Players with at least two seasons averaging 26+ minutes and playing 45+ games. The Explorer’s starter filter also includes qualifying current-season players.',
    '至少两个赛季场均出场 26 分钟及以上且各打满至少 45 场的球员。球员库的首发筛选还包含符合条件的本赛季球员。',
  ],
} as const;

function HelpButton({ label, children, inline = false }: { label: string; children: ReactNode; inline?: boolean }) {
  const { t } = useLang();
  const id = useId();
  return (
    <span className={inline ? 'info-tip compact-help' : 'info-tip'}>
      <button type="button" popoverTarget={id} onClick={(event) => event.stopPropagation()}
        aria-label={t(`About ${label}`, `了解${label}`)} aria-controls={id}>
        <CircleHelp size={15} aria-hidden="true" />
      </button>
      <span id={id} popover="auto" role="note" aria-label={label} className="term-popover"
        onClick={(event) => event.stopPropagation()}>
        <strong className="block text-sm text-white mb-1">{label}</strong>
        <span className="block text-sm text-slate-300 leading-relaxed">{children}</span>
      </span>
    </span>
  );
}

export function InfoTip({ term }: { term: keyof typeof TERMS }) {
  const { t } = useLang();
  const [en, zh, detailEn, detailZh] = TERMS[term];
  return <HelpButton label={t(en, zh)}>{t(detailEn, detailZh)}</HelpButton>;
}

export function Explanation({ label, children, className = '' }: {
  label: string; children: ReactNode; className?: string;
}) {
  return (
    <>
      <HelpButton label={label} inline>{children}</HelpButton>
      <span className={`inline-explanation ${className}`}>{children}</span>
    </>
  );
}
