import { useLang } from '../i18n/LanguageContext';

export function CareerToggle({ value, onChange }: { value: boolean; onChange: (value: boolean) => void }) {
  const { t } = useLang();
  return (
    <div role="group" aria-label={t('Career chart range', '生涯图表范围')} className="flex rounded-lg border border-slate-700 bg-slate-900 p-0.5 text-[11px] font-semibold">
      {[false, true].map(full => (
        <button key={String(full)} type="button" aria-pressed={value === full}
          onClick={() => onChange(full)}
          className={`rounded-md px-3 py-1.5 cursor-pointer transition-colors ${full === value ? 'bg-cyan-500/25 text-cyan-300' : 'text-slate-400 hover:text-white'}`}>
          {full ? t('Full career', '完整生涯') : t('Forecast', '预测')}
        </button>
      ))}
    </div>
  );
}
