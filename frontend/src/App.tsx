import scenarios from './api/scenarios.json';
import { lazy, Suspense, useEffect, useState } from 'react';
import { LanguageProvider, useLang } from './i18n/LanguageContext';
import { Layout, type NavTab } from './components/Layout';
import { QuickSearchModal } from './components/QuickSearchModal';
import { SkeletonLoader } from './components/SkeletonLoader';
import { api } from './api/client';
import { ForecastProvider } from './components/ForecastSettings';
import type { SummaryStats } from './types';

// Route-level code splitting for faster initial page load
const ExplorerPage = lazy(() => import('./pages/ExplorerPage').then((m) => ({ default: m.ExplorerPage })));
const PlayerProjectionPage = lazy(() =>
  import('./pages/PlayerProjectionPage').then((m) => ({ default: m.PlayerProjectionPage }))
);
const ComparePage = lazy(() => import('./pages/ComparePage').then((m) => ({ default: m.ComparePage })));
const CustomProspectPage = lazy(() =>
  import('./pages/CustomProspectPage').then((m) => ({ default: m.CustomProspectPage }))
);
const PlaystyleQuizPage = lazy(() =>
  import('./pages/PlaystyleQuizPage').then((m) => ({ default: m.PlaystyleQuizPage }))
);
const ModelLabPage = lazy(() => import('./pages/ModelLabPage').then((m) => ({ default: m.ModelLabPage })));

function PageLoader() {
  const { t } = useLang();
  return <SkeletonLoader label={t('Loading module...', '正在加载页面模块...')} />;
}

function AppInner() {
  const { t } = useLang();
  const [activeTab, setActiveTab] = useState<NavTab>('explorer');
  const [selectedPlayerId, setSelectedPlayerId] = useState<string | null>('5142718');
  const [rookie, setRookie] = useState(false);
  const [summary, setSummary] = useState<SummaryStats | null>(null);
  const [searchOpen, setSearchOpen] = useState(false);
  const [quizFocus, setQuizFocus] = useState(false);

  const loadSummary = () => {
    api.getSummary().then(setSummary).catch(console.error);
  };

  useEffect(() => {
    loadSummary();
  }, []);

  // Global Ctrl+K / Cmd+K quick player jump
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        document.querySelector<HTMLElement>('[popover]:popover-open')?.hidePopover();
        setSearchOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const handleSelectPlayer = (playerId: string, rookieSeason = false) => {
    if (import.meta.env.MODE === 'pages' && !scenarios.players.includes(playerId)) {
      window.alert(t('This player is outside the web edition. Open the full local app to explore their forecast.', '网页版未收录该球员。请在本地完整版中查看该球员的预测。'));
      return;
    }
    setSelectedPlayerId(playerId);
    setRookie(rookieSeason);
    setActiveTab('projection');
    setQuizFocus(false);
    window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  };

  return (
    <ForecastProvider>
    <Layout
      activeTab={activeTab}
      onTabChange={setActiveTab}
      onOpenSearch={() => setSearchOpen(true)}
      focusMode={activeTab === 'quiz' && quizFocus}
    >
      {import.meta.env.MODE === 'pages' && !quizFocus && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300">
          <span>{t(`Web edition · ${scenarios.players.length} players · Preset forecasts`, `网页版 · ${scenarios.players.length} 名精选球员 · 预设预测`)}</span>
          <a className="text-cyan-300 hover:underline" href="https://github.com/SamLi46267/hoopatlas#getting-started" target="_blank" rel="noopener noreferrer">
            {t('Get the full local app ↗', '获取本地完整版 ↗')}
          </a>
        </div>
      )}
      <div className="app-page" key={activeTab}>
        <Suspense fallback={<PageLoader />}>
        {activeTab === 'explorer' && (
          <ExplorerPage onSelectPlayer={handleSelectPlayer} summary={summary} />
        )}
        {activeTab === 'projection' && (
          <PlayerProjectionPage
            playerId={selectedPlayerId}
            rookie={rookie}
            onBack={() => setActiveTab('explorer')}
            onSelectPlayer={handleSelectPlayer}
          />
        )}
        {activeTab === 'compare' && <ComparePage onSelectPlayer={handleSelectPlayer} />}
        {activeTab === 'prospect' && (
          <CustomProspectPage summary={summary} onSelectPlayer={handleSelectPlayer} />
        )}
        {activeTab === 'quiz' && (
          <PlaystyleQuizPage onSelectPlayer={handleSelectPlayer} focusMode={quizFocus}
            onFocusModeChange={setQuizFocus} shortcutsEnabled={!searchOpen} />
        )}
        {activeTab === 'model' && (
          <ModelLabPage summary={summary} onRefreshDone={loadSummary} />
        )}
        </Suspense>
      </div>

      <QuickSearchModal
        open={searchOpen}
        onClose={() => setSearchOpen(false)}
        onSelectPlayer={handleSelectPlayer}
      />
    </Layout>
    </ForecastProvider>
  );
}

export default function App() {
  return (
    <LanguageProvider>
      <AppInner />
    </LanguageProvider>
  );
}
