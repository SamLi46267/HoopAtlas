import { createContext, useContext, useState, type ReactNode } from 'react';
import { useLang } from '../i18n/LanguageContext';
import { CM_PER_INCH, KG_PER_POUND, splitInches, joinInches, fromCentimeters } from '../api/measurements';

type Units = 'imperial' | 'metric';
const storageKey = 'nba_lab_units';
const UnitContext = createContext<{ units: Units; select: (units: Units) => void } | null>(null);

export function MeasurementProvider({ children }: { children: ReactNode }) {
  const [units, setUnits] = useState<Units>(() => {
    try { return localStorage.getItem(storageKey) === 'metric' ? 'metric' : 'imperial'; }
    catch { return 'imperial'; }
  });
  function select(next: Units) {
    setUnits(next);
    try { localStorage.setItem(storageKey, next); } catch {}
  }
  return <UnitContext.Provider value={{ units, select }}>{children}</UnitContext.Provider>;
}

export function useMeasurements() {
  const context = useContext(UnitContext);
  if (!context) throw new Error('Missing MeasurementProvider');
  const { t } = useLang();
  const metric = context.units === 'metric';
  const length = (value?: number | null) => {
    if (value == null || !Number.isFinite(value) || value <= 0) return '—';
    if (metric) return `${(value * CM_PER_INCH).toFixed(1)} ${t('cm', '厘米')}`;
    const { feet, inches } = splitInches(value);
    return t(`${feet} ft ${inches} in`, `${feet} 英尺 ${inches} 英寸`);
  };
  const weight = (value?: number | null) => value == null || !Number.isFinite(value) || value <= 0 ? '—'
    : metric ? `${(value * KG_PER_POUND).toFixed(1)} ${t('kg', '千克')}` : `${Math.round(value)} ${t('lbs', '磅')}`;
  return { ...context, metric, length, weight };
}

export function UnitPicker() {
  const { t } = useLang();
  const { units, select } = useMeasurements();
  return <div role="group" aria-label={t('Measurement units', '计量单位')} className="flex gap-1 rounded-lg border border-slate-700 bg-slate-900 p-0.5 text-[11px] font-semibold">
    {(['imperial', 'metric'] as const).map(value => <button key={value} type="button" aria-pressed={units === value}
      onClick={() => select(value)}
      className={`flex-1 rounded-md px-3 py-1.5 cursor-pointer transition-colors ${units === value ? 'bg-cyan-500/25 text-cyan-300' : 'text-slate-400 hover:text-white'}`}>
      {value === 'imperial' ? t('Imperial · ft/in', '英制 · 英尺/英寸') : t('Metric · cm', '公制 · 厘米')}
    </button>)}
  </div>;
}

export function LengthInputs({ label, value, min, max, onChange }: {
  label: string; value: number | ''; min: number; max: number; onChange: (value: number | '') => void;
}) {
  const { t } = useLang();
  const { metric } = useMeasurements();
  const parts = value === '' ? null : splitInches(value);
  const [feet, setFeet] = useState(parts ? String(parts.feet) : '');
  const [inches, setInches] = useState(parts ? String(parts.inches) : '');
  const [cm, setCm] = useState(value === '' ? '' : String(Math.round(value * CM_PER_INCH * 10000) / 10000));
  const control = 'w-full min-w-0 px-2 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white tabular-nums';
  return metric ? <div className="flex items-center gap-1 mt-1">
    <input aria-label={`${label} (${t('cm', '厘米')})`} required type="number" min={Math.round(min * CM_PER_INCH * 100) / 100} max={Math.round(max * CM_PER_INCH * 100) / 100} step="any" value={cm}
      onChange={event => { setCm(event.target.value); onChange(fromCentimeters(event.target.value)); }} className={control} />
    <span className="text-[10px] text-slate-400">{t('cm', '厘米')}</span>
  </div> : <div className="flex items-center gap-1 mt-1">
    <input aria-label={`${label} (${t('feet', '英尺')})`} required type="number" min={Math.floor(min / 12)} max={Math.floor(max / 12)} step={1} value={feet}
      onChange={event => { setFeet(event.target.value); onChange(joinInches(event.target.value, inches)); }} className={control} />
    <span className="text-[10px] text-slate-400">{t('ft', '英尺')}</span>
    <input aria-label={`${label} (${t('inches', '英寸')})`} required type="number" min={0} max={11.999999} step="any" value={inches}
      onChange={event => { setInches(event.target.value); onChange(joinInches(feet, event.target.value)); }} className={control} />
    <span className="text-[10px] text-slate-400">{t('in', '英寸')}</span>
  </div>;
}
