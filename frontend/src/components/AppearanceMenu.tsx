import { useLayoutEffect, useState } from 'react';
import { BookOpen, Check, Settings2 } from 'lucide-react';
import { useLang } from '../i18n/LanguageContext';
import { ModelPicker } from './ForecastSettings';
import { SettingsGuide } from './SettingsGuide';
import { UnitPicker } from './MeasurementSettings';

const THEMES = [
  ['war-room', 'Dark War-Room', '深色战术室', 'Rich midnight navy', '深邃午夜蓝'],
  ['slate', 'Soft Slate', '柔和灰蓝', 'Softer contrast for long sessions', '柔和对比，适合长时间使用'],
  ['forest', 'Courtside Pine', '球场松绿', 'Soft green and mint', '柔和绿与薄荷青'],
  ['ocean', 'Pacific Blue', '太平洋蓝', 'Deep ocean and sky blue', '深海蓝与晴空蓝'],
  ['plum', 'After Hours', '夜幕紫', 'Dark plum and lilac', '深梅紫与丁香紫'],
  ['clay', 'Red Rock', '赤岩红', 'Warm charcoal and coral', '暖炭灰与珊瑚橙'],
  ['daylight', 'Daylight', '日光白', 'Clean white and soft gray', '洁净白与柔和灰'],
] as const;

type Appearance = { theme: typeof THEMES[number][0]; density: 'comfortable' | 'compact'; explanations: boolean };
const STORAGE_KEY = 'nba_lab_appearance';

function readAppearance(): Appearance {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
    return {
      theme: THEMES.find(([key]) => key === saved?.theme)?.[0] ?? 'war-room',
      density: saved?.density === 'compact' ? 'compact' : 'comfortable',
      explanations: saved?.explanations === true,
    };
  } catch {
    return { theme: 'war-room', density: 'comfortable', explanations: false };
  }
}

export function AppearanceMenu() {
  const { t } = useLang();
  const [appearance, setAppearance] = useState(readAppearance);
  const [guide, setGuide] = useState(false);

  useLayoutEffect(() => {
    document.documentElement.dataset.theme = appearance.theme;
    document.documentElement.dataset.density = appearance.density;
    document.documentElement.dataset.explanations = appearance.explanations ? 'on' : 'off';
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(appearance));
    } catch {}
  }, [appearance]);

  return (
    <>
      <button type="button" popoverTarget="appearance-menu" className="header-control"
        aria-label={t('Settings', '设置')} title={t('Settings', '设置')}>
        <Settings2 className="w-4 h-4 text-slate-300" aria-hidden="true" />
        <span className="hidden sm:inline">{t('Settings', '设置')}</span>
      </button>
      <div id="appearance-menu" popover="auto" className="appearance-menu" data-guide={guide}>
        <div className="grid grid-cols-2 gap-2" role="group" aria-label={t('Settings sections', '设置分类')}>
          <button type="button" aria-pressed={!guide} onClick={() => setGuide(false)} className="appearance-option justify-center font-semibold text-sm">
            <Settings2 size={15} />{t('Settings', '设置')}
          </button>
          <button type="button" aria-pressed={guide} onClick={() => setGuide(true)} className="appearance-option justify-center font-semibold text-sm">
            <BookOpen size={15} />{t('Guide', '使用指南')}
          </button>
        </div>
        {guide ? <SettingsGuide /> : <>
        <div className="mt-4 border-b border-slate-700 pb-4 space-y-2">
          <ModelPicker />
          <p className="text-xs text-slate-400">{t('Applies to Projection, What-If, Compare and Prospect.', '适用于球员预测、假设模拟、对比及新秀评估。')}</p>
        </div>
        <div className="space-y-2 mt-4" role="group" aria-label={t('Theme', '主题')}>
          <div className="section-label">{t('Theme', '主题')}</div>
          <div className="grid grid-cols-2 gap-2">
            {THEMES.map(([key, en, zh, detailEn, detailZh]) => (
              <button key={key} type="button" aria-pressed={appearance.theme === key}
                title={t(detailEn, detailZh)}
                onClick={() => setAppearance((prev) => ({ ...prev, theme: key }))}
                className="appearance-option theme-option">
                <span className="theme-swatch" data-theme={key} aria-hidden="true" />
                <span className="text-xs font-semibold">{t(en, zh)}</span>
                {appearance.theme === key && <Check size={14} aria-hidden="true" />}
              </button>
            ))}
          </div>
        </div>
        <div className="mt-4 space-y-2" role="group" aria-label={t('Spacing density', '间距密度')}>
          <div className="section-label">{t('Spacing density', '间距密度')}</div>
          <div className="grid grid-cols-2 gap-2">
            {(['comfortable', 'compact'] as const).map((density) => (
              <button key={density} type="button" aria-pressed={appearance.density === density}
                onClick={() => setAppearance((prev) => ({ ...prev, density }))}
                className="appearance-option justify-center text-xs font-semibold">
                {density === 'comfortable' ? t('Comfortable', '舒适') : t('Compact', '紧凑')}
              </button>
            ))}
          </div>
        </div>
        <div className="mt-4 space-y-2">
          <div className="section-label">{t('Measurement units', '计量单位')}</div>
          <UnitPicker />
        </div>
        <button type="button" role="switch" aria-checked={appearance.explanations}
          onClick={() => setAppearance(prev => ({ ...prev, explanations: !prev.explanations }))}
          className="appearance-option mt-4 justify-between text-sm font-semibold">
          {t('Inline explanations', '页面说明')}
          <span className={`explanation-switch ${appearance.explanations ? 'is-on' : ''}`} aria-hidden="true"><span /></span>
        </button>
        </>}
      </div>
    </>
  );
}
