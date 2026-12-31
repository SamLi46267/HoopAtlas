import { useLayoutEffect, useState } from 'react';
import { BookOpen, Check, Settings2 } from 'lucide-react';
import { useLang } from '../i18n/LanguageContext';
import { ModelPicker } from './ForecastSettings';
import { SettingsGuide } from './SettingsGuide';

type Appearance = { theme: 'war-room' | 'slate'; density: 'comfortable' | 'compact'; explanations: boolean };
const STORAGE_KEY = 'nba_lab_appearance';

function readAppearance(): Appearance {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
    return {
      theme: saved?.theme === 'slate' ? 'slate' : 'war-room',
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

  const themes = [
    { key: 'war-room', label: t('Dark War-Room', '深色战术室'), detail: t('Rich midnight navy', '深邃午夜蓝'), color: '#101a2b' },
    { key: 'slate', label: t('Soft Slate', '柔和灰蓝'), detail: t('Softer contrast for long sessions', '柔和对比，适合长时间使用'), color: '#29394c' },
  ] as const;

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
          {themes.map((theme) => (
            <button key={theme.key} type="button" aria-pressed={appearance.theme === theme.key}
              onClick={() => setAppearance((prev) => ({ ...prev, theme: theme.key }))}
              className="appearance-option">
              <span className="theme-swatch" style={{ backgroundColor: theme.color }} aria-hidden="true" />
              <span className="flex-1 text-left">
                <span className="block font-semibold text-sm">{theme.label}</span>
                <span className="block text-xs text-slate-400">{theme.detail}</span>
              </span>
              {appearance.theme === theme.key && <Check className="w-4 h-4 text-amber-400" aria-hidden="true" />}
            </button>
          ))}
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
