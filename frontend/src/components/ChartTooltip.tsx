import type { ReactNode } from 'react';
import type { TooltipContentProps } from 'recharts';
import type { MetricBand } from '../types';
import { useLang } from '../i18n/LanguageContext';

export function ChartTooltipCard({ title, subtitle, children }: { title: ReactNode; subtitle?: string; children: ReactNode }) {
  return (
    <div className="chart-tooltip">
      <div className="font-bold text-white text-sm">{title}</div>
      {subtitle && <div className="text-xs text-slate-400 mt-0.5">{subtitle}</div>}
      <div className="mt-2 space-y-1.5">{children}</div>
    </div>
  );
}

export function TooltipValues({ rows }: { rows: { label: string; value: ReactNode; color?: string }[] }) {
  return (
    <dl className="space-y-1">
      {rows.map((row, index) => (
        <div key={`${row.label}-${index}`} className="flex items-center justify-between gap-4">
          <dt className="flex items-center gap-1.5 text-slate-300">
            {row.color && <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: row.color }} />}
            {row.label}
          </dt>
          <dd className="text-white font-bold whitespace-nowrap">{row.value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function ProjectionBandDetails({ band, survival, format }: { band: MetricBand; survival: number; format: (value: number) => string }) {
  const { t } = useLang();
  return (
    <div className="space-y-1">
      <div className="chart-band">
        {[
          { label: t('Floor', '下限'), value: band.floor, primary: false },
          { label: t('Median', '中位'), value: band.median, primary: true },
          { label: t('Ceiling', '上限'), value: band.ceiling, primary: false },
        ].map((point) => (
          <div key={point.label}>
            <div className="text-[11px] text-slate-400">{point.label}</div>
            <div className={point.primary ? 'font-black text-amber-300' : 'font-semibold text-slate-200'}>{format(point.value)}</div>
          </div>
        ))}
      </div>
      <TooltipValues rows={[{ label: t('Survival probability', '留在联盟概率'), color: '#34d399', value: `${survival.toFixed(1)}%` }]} />
    </div>
  );
}

type SeriesTooltipProps = Pick<TooltipContentProps<number, string>, 'active' | 'payload' | 'label'> & {
  precision?: number;
};

export function SeriesTooltip({ active, payload, label, precision = 1 }: SeriesTooltipProps) {
  const { t } = useLang();
  if (!active || !payload?.length) return null;
  return (
    <ChartTooltipCard title={label ?? t('Chart values', '图表数值')}>
      <TooltipValues rows={payload.map((item) => ({
        label: String(item.name ?? item.dataKey ?? ''),
        value: typeof item.value === 'number' ? item.value.toFixed(precision) : String(item.value ?? '—'),
        color: item.color,
      }))} />
    </ChartTooltipCard>
  );
}
