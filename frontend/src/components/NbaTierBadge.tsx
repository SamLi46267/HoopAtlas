import { TrendingUp } from 'lucide-react';
import { useLang } from '../i18n/LanguageContext';
import type { NbaTier } from '../types';

const colors = [
  'border-amber-400/35 bg-amber-400/10 text-amber-300',
  'border-cyan-400/30 bg-cyan-400/10 text-cyan-300',
  'border-indigo-400/35 bg-indigo-400/10 text-indigo-200',
  'border-slate-500/50 bg-slate-700/25 text-slate-200',
  'border-slate-600/50 bg-slate-800/35 text-slate-300',
];

export function NbaTierBadge({ tier, compact = false }: { tier?: NbaTier; compact?: boolean }) {
  const { t } = useLang();
  if (!tier) return null;
  const levels = {
    superstar: t('Superstar', '超级巨星'), star: t('Star', '球星'), all_star: t('All-Star', '全明星'),
    starter: t('Starter', '首发'), bench: t('Bench', '替补'),
  };
  const rookies = {
    elite: t('Elite', '顶级'), standout: t('Standout', '亮眼'), starter: t('Starter', '首发'),
    rotation: t('Rotation', '轮换'), developing: t('Developing', '培养'),
  };
  const role = levels[tier.level];
  const rookie = tier.rookie;
  const grade = rookie ? Object.keys(rookies).indexOf(rookie) : -1;
  const upside = t('High upside', '高潜力');
  const provisional = t('Provisional · fewer than 350 minutes', '暂定等级 · 出场不足 350 分钟');
  const pill = 'inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap ';
  return (
    <span className="inline-flex items-center flex-wrap gap-1.5">
      {(!compact || !rookie) && (
        <span className={pill + colors[Object.keys(levels).indexOf(tier.level)]}
          title={t('Season performance tier, not an award', '赛季表现等级，非官方荣誉')}>
          {role}
          {tier.peak && tier.peak !== tier.level && <span className="text-slate-200">
            → {t('Peak', '巅峰')}: {levels[tier.peak]}
          </span>}
        </span>
      )}
      {rookie && (
        <span className={pill + colors[grade]} title={t(`Rookie tier · NBA role: ${role}`, `新秀等级 · NBA 定位：${role}`)}>
          R{grade + 1} · {rookies[rookie]}{t(' rookie', '新秀')}
        </span>
      )}
      {tier.high_upside && <span className="inline-flex gap-1 items-center text-emerald-300 text-[11px] font-bold" title={upside}>
        <TrendingUp size={15} aria-hidden="true" /><span className={compact ? 'sr-only' : ''}>{upside}</span>
      </span>}
      {tier.limited && <span title={provisional} className="text-slate-400 text-xs">
        <span aria-hidden="true">{compact ? '*' : t('Provisional', '暂定')}</span><span className="sr-only">{provisional}</span>
      </span>}
    </span>
  );
}
