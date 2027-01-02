import { lazy, Suspense, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { LanguageProvider, useLang } from './i18n/LanguageContext';
import { Layout, type NavTab } from './components/Layout';
import { QuickSearchModal } from './components/QuickSearchModal';
import { SkeletonLoader } from './components/SkeletonLoader';
import { api } from './api/client';
import { ForecastProvider } from './components/ForecastSettings';
import { MeasurementProvider } from './components/MeasurementSettings';
import type { PlayerRow, SummaryStats } from './types';
import type { ReviewSnapshot } from './components/AgentReviewButton';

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
const AgentPage = import.meta.env.MODE === 'pages' ? null : lazy(() => import('./pages/AgentPage').then((m) => ({ default: m.AgentPage })));

function PageLoader() {
  const { t } = useLang();
  return <SkeletonLoader label={t('Loading module...', '正在加载页面模块...')} />;
}

function AppInner() {
  const { t } = useLang();
  const [activeTab, setActiveTab] = useState<NavTab>('explorer');
  const [visitedTabs, setVisitedTabs] = useState<NavTab[]>(['explorer']);
  const scrollPositions = useRef<Partial<Record<NavTab, number>>>({});
  const [selectedPlayerId, setSelectedPlayerId] = useState<string | null>('5142718');
  const [rookie, setRookie] = useState(false);
  const [primePlayers, setPrimePlayers] = useState<PlayerRow[]>([]);
  const [comparePrime, setComparePrime] = useState(false);
  const [summary, setSummary] = useState<SummaryStats | null>(null);
  const [searchOpen, setSearchOpen] = useState(false);
  const [quizFocus, setQuizFocus] = useState(false);
  const [review, setReview] = useState<{ snapshot: ReviewSnapshot; revision: number } | null>(null);
  const focusMode = activeTab === 'quiz' && quizFocus;

  const navigate = (tab: NavTab) => {
    if (tab === activeTab) return;
    scrollPositions.current[activeTab] = window.scrollY;
    setVisitedTabs((previous) => previous.includes(tab) ? previous : [...previous, tab]);
    setActiveTab(tab);
  };
  const onReview = import.meta.env.MODE === 'pages' ? undefined : (snapshot: ReviewSnapshot) => {
    setReview((previous) => ({ snapshot, revision: (previous?.revision ?? 0) + 1 }));
    navigate('agent');
  };

  useLayoutEffect(() => {
    window.scrollTo({ top: scrollPositions.current[activeTab] ?? 0, behavior: 'instant' });
  }, [activeTab]);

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
    setSelectedPlayerId(playerId);
    setRookie(rookieSeason);
    scrollPositions.current.projection = 0;
    navigate('projection');
    if (activeTab === 'projection') window.scrollTo({ top: 0, behavior: 'instant' });
  };

  const pages = {
    explorer: <ExplorerPage onSelectPlayer={handleSelectPlayer} summary={summary}
      primePlayers={primePlayers} onPrimeChange={setPrimePlayers} onComparePrime={() => {
        setComparePrime(true);
        scrollPositions.current.compare = 0;
        navigate('compare');
      }} />,
    projection: <PlayerProjectionPage playerId={selectedPlayerId} rookie={rookie}
      onBack={() => navigate('explorer')} onSelectPlayer={handleSelectPlayer} onReview={onReview} />,
    compare: <ComparePage onSelectPlayer={handleSelectPlayer} onReview={onReview}
      primePlayers={primePlayers} onPrimeChange={setPrimePlayers} prime={comparePrime} onPrimeMode={setComparePrime} />,
    prospect: <CustomProspectPage summary={summary} onSelectPlayer={handleSelectPlayer} onReview={onReview} />,
    quiz: <PlaystyleQuizPage onSelectPlayer={handleSelectPlayer} focusMode={quizFocus}
      onFocusModeChange={setQuizFocus} active={activeTab === 'quiz'}
      shortcutsEnabled={activeTab === 'quiz' && !searchOpen} />,
    model: <ModelLabPage summary={summary} onRefreshDone={loadSummary} onReview={onReview} />,
    agent: AgentPage ? <AgentPage key={review?.revision ?? 0}
      snapshot={review?.snapshot ?? null} onNavigate={navigate} /> : null,
  };

  return (
    <ForecastProvider>
    <Layout
      activeTab={activeTab}
      onTabChange={navigate}
      onOpenSearch={() => setSearchOpen(true)}
      focusMode={focusMode}
    >
      {import.meta.env.MODE === 'pages' && !focusMode && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300">
          <span>{summary ? t(`Web edition · ${summary.total_players.toLocaleString()} players`, `网页版 · ${summary.total_players.toLocaleString()} 名球员`) : t('Web edition', '网页版')}</span>
          <a className="text-cyan-300 hover:underline" href="https://github.com/SamLi46267/hoopatlas#getting-started" target="_blank" rel="noopener noreferrer">
            {t('Get the full local app ↗', '获取本地完整版 ↗')}
          </a>
        </div>
      )}
      <div className="relative min-w-0">
        {visitedTabs.map((tab) => (
          <div className="app-page" key={tab} inert={activeTab !== tab}>
            <Suspense fallback={<PageLoader />}>{pages[tab]}</Suspense>
          </div>
        ))}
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
      <MeasurementProvider><AppInner /></MeasurementProvider>
    </LanguageProvider>
  );
}
