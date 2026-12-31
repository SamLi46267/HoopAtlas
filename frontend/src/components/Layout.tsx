import { type ReactNode } from 'react';
import { Activity, Bot, Compass, FlaskConical, GitCompare, Globe, LayoutDashboard, Search, UserPlus } from 'lucide-react';
import { useLang } from '../i18n/LanguageContext';
import { AppearanceMenu } from './AppearanceMenu';
import mark from '../assets/hoopatlas.png';
import animatedMark from '../assets/hoopatlas.webp';

export type NavTab = 'explorer' | 'projection' | 'compare' | 'prospect' | 'quiz' | 'model' | 'agent';

interface LayoutProps {
  activeTab: NavTab;
  onTabChange: (tab: NavTab) => void;
  onOpenSearch: () => void;
  focusMode?: boolean;
  children: ReactNode;
}

export function Layout({ activeTab, onTabChange, onOpenSearch, focusMode = false, children }: LayoutProps) {
  const { lang, toggleLang, t } = useLang();

  const tabs: Array<{ id: NavTab; en: string; zh: string; icon: any }> = [
    { id: 'explorer', en: 'Explorer', zh: '球员库', icon: LayoutDashboard },
    { id: 'projection', en: 'Projection', zh: '发展预测', icon: Activity },
    { id: 'compare', en: 'Compare', zh: '横向对比', icon: GitCompare },
    { id: 'prospect', en: 'Prospect', zh: '自定义新秀', icon: UserPlus },
    { id: 'quiz', en: '100-Q Playbook', zh: '100题战术板', icon: Compass },
    { id: 'model', en: 'Model Lab', zh: '模型实验室', icon: FlaskConical },
    ...(import.meta.env.MODE === 'pages' ? [] : [{ id: 'agent' as const, en: 'AI Agent', zh: 'AI 智能体', icon: Bot }]),
  ];

  return (
    <div className={`app-shell min-h-screen bg-[#070b14] text-slate-100 flex flex-col ${focusMode ? 'is-focus' : ''}`}>
      <header className="app-header sticky top-0 z-40 border-b border-slate-800/80 bg-[#070b14]/95">
        <div className="max-w-7xl mx-auto px-3 sm:px-5 py-2 flex flex-wrap xl:flex-nowrap items-center justify-between gap-2">
          <button
            onClick={() => onTabChange('explorer')}
            type="button"
            className="flex items-center gap-2 cursor-pointer shrink-0"
            aria-label={t('HoopAtlas home', 'HoopAtlas 首页')}
          >
            <picture className="shrink-0">
              <source media="(prefers-reduced-motion: no-preference)" type="image/webp" srcSet={animatedMark} />
              <img src={mark} width={40} height={40} alt="" />
            </picture>
            <div className="font-bold text-sm tracking-tight text-white whitespace-nowrap">
              Hoop<span className="text-amber-400">Atlas</span>
            </div>
          </button>

          <nav aria-label={t('Main navigation', '主导航')} className="order-3 xl:order-2 w-full xl:w-auto min-w-0 flex items-center gap-1 overflow-x-auto p-1">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => onTabChange(tab.id)}
                  aria-current={active ? 'page' : undefined}
                  className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-all cursor-pointer shrink-0 ${
                    active
                      ? 'bg-amber-500/15 text-amber-300 border border-amber-500/35 shadow-sm'
                      : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/60 border border-transparent'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  <span>{t(tab.en, tab.zh)}</span>
                </button>
              );
            })}
          </nav>

          <div className="order-2 xl:order-3 flex items-center gap-1.5 shrink-0">
            <AppearanceMenu />
            <button
              onClick={onOpenSearch}
              className="header-control"
              title={t('Quick Jump (Ctrl+K)', '快速跳转 (Ctrl+K)')}
              aria-label={t('Quick Jump (Ctrl+K)', '快速跳转 (Ctrl+K)')}
            >
              <Search className="w-3.5 h-3.5 text-amber-400" />
              <span className="hidden sm:inline font-mono text-[11px] text-slate-400">Ctrl+K</span>
            </button>
            <button
              onClick={toggleLang}
              className="header-control"
              title="Switch language / 切换语言"
              aria-label={t('Switch to Chinese', '切换至英文')}
            >
              <Globe className="w-3.5 h-3.5 text-cyan-400" />
              <span>{lang === 'en' ? '中文' : 'EN'}</span>
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 min-w-0">{children}</main>

      <footer className="border-t border-slate-800/60 py-4 text-center text-xs text-slate-500">
        HoopAtlas
      </footer>
    </div>
  );
}
