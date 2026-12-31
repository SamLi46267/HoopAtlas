import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Check,
  Compass,
  Grid3X3,
  Maximize2,
  Minimize2,
  RotateCcw,
  Sparkles,
  Trophy,
  Wand2,
  Zap,
} from 'lucide-react';
import {
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import { api } from '../api/client';
import type { QuizDataResponse, QuizEvaluateResponse, QuizQuestion } from '../types';
import { useLang } from '../i18n/LanguageContext';
import { PlaybookCourt } from '../components/PlaybookCourt';
import { OrderRanker } from '../components/OrderRanker';
import { PlayerAvatar } from '../components/PlayerAvatar';
import { ShareCardExport } from '../components/ShareCardExport';
import { SkeletonLoader } from '../components/SkeletonLoader';
import { Explanation, InfoTip } from '../components/InfoTip';
import { SeriesTooltip } from '../components/ChartTooltip';
import { canUseQuizShortcut } from '../components/quizShortcuts';
import { answersForQuestions, questionsForMode, type QuizMode } from '../api/quizModes';

interface PlaystyleQuizPageProps {
  onSelectPlayer: (playerId: string) => void;
  focusMode: boolean;
  onFocusModeChange: (focused: boolean) => void;
  active: boolean;
  shortcutsEnabled: boolean;
}

const STORAGE_KEY = 'nba_lab_quiz_answers_v1';

const SCALE_LABELS = [
  { v: 1, en: '1 · Never / Strongly Disagree', zh: '1 · 从不 / 非常不同意' },
  { v: 2, en: '2 · Rarely / Disagree', zh: '2 · 较少 / 不太同意' },
  { v: 3, en: '3 · Sometimes / Neutral', zh: '3 · 偶尔 / 中立' },
  { v: 4, en: '4 · Often / Agree', zh: '4 · 经常 / 比较同意' },
  { v: 5, en: '5 · Always / Strongly Agree', zh: '5 · 总是 / 非常同意' },
];

function isAnswered(question: QuizQuestion, answer: unknown) {
  if (question.type === 'playbook_order' || question.type === 'order') {
    return Array.isArray(answer) && answer.length >= 2;
  }
  return answer !== undefined && answer !== null && answer !== '';
}

export function PlaystyleQuizPage({ onSelectPlayer, focusMode, onFocusModeChange, active, shortcutsEnabled }: PlaystyleQuizPageProps) {
  const { t } = useLang();
  const [quizData, setQuizData] = useState<QuizDataResponse | null>(null);
  const [quizMode, setQuizMode] = useState<QuizMode>('full');
  const [currentIdx, setCurrentIdx] = useState(0);
  const [hoverOpt, setHoverOpt] = useState<string | null>(null);
  const [navigatorOpen, setNavigatorOpen] = useState(false);
  const [autoAdvance, setAutoAdvance] = useState(false);
  const [courtPlaying, setCourtPlaying] = useState(() => !window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const promptRef = useRef<HTMLHeadingElement>(null);
  const [eraFilter, setEraFilter] = useState<string>('all');
  const [answers, setAnswers] = useState<Record<string, any>>(() => {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
    } catch {
      return {};
    }
  });
  const [result, setResult] = useState<QuizEvaluateResponse | null>(null);
  const [evaluating, setEvaluating] = useState(false);

  useEffect(() => {
    api.getQuizQuestions().then(setQuizData).catch(console.error);
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(answers));
    } catch {
      // ignore
    }
  }, [answers]);

  const questions = useMemo(() => questionsForMode(quizData, quizMode), [quizData, quizMode]);

  const q = questions[Math.min(currentIdx, Math.max(0, questions.length - 1))];

  const answeredCount = useMemo(
    () => questions.filter((item) => isAnswered(item, answers[String(item.id)])).length,
    [questions, answers]
  );

  const goTo = useCallback((index: number) => {
    setCurrentIdx(Math.max(0, Math.min(questions.length - 1, index)));
    setHoverOpt(null);
    setNavigatorOpen(false);
    promptRef.current?.focus({ preventScroll: true });
    promptRef.current?.scrollIntoView({ block: 'nearest' });
  }, [questions.length]);

  const setAnswer = useCallback((qid: number, val: any) => {
    setAnswers((prev) => ({ ...prev, [String(qid)]: val }));
    setHoverOpt(null);
    if (autoAdvance && q?.id === qid && currentIdx < questions.length - 1 &&
      (q.type === 'scale' || q.type === 'choice' || q.type === 'playbook_choice')) {
      goTo(currentIdx + 1);
    }
  }, [autoAdvance, q, currentIdx, questions.length, goTo]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (!q || result || evaluating || navigatorOpen || !shortcutsEnabled || !canUseQuizShortcut(event)) return;
      if (q.type === 'scale' && /^[1-5]$/.test(event.key)) {
        event.preventDefault();
        setAnswer(q.id, Number(event.key));
      } else if (q.type === 'choice' || q.type === 'playbook_choice') {
        const option = q.options?.find((opt) => opt.key.toLowerCase() === event.key.toLowerCase());
        if (option) {
          event.preventDefault();
          setAnswer(q.id, option.key);
        }
      }
      if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
        event.preventDefault();
        goTo(currentIdx + (event.key === 'ArrowRight' ? 1 : -1));
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [q, result, evaluating, navigatorOpen, shortcutsEnabled, currentIdx, setAnswer, goTo]);

  const evaluate = async (ans = answers, era = eraFilter) => {
    setEvaluating(true);
    try {
      const res = await api.evaluateQuiz(answersForQuestions(questions, ans), era);
      setResult({ ...res, total_questions: questions.length });
      onFocusModeChange(false);
    } catch (e) {
      console.error(e);
    } finally {
      setEvaluating(false);
    }
  };

  const quickDemoFill = (persona: 'pg' | '3d' | 'big') => {
    if (!quizData) return;
    const next: Record<string, any> = {};
    for (const item of questions) {
      const id = String(item.id);
      if (item.type === 'playbook_order' || item.type === 'order') {
        const opts = [...(item.options || [])];
        opts.sort((a, b) => {
          const score = (o: any) => {
            const w = o.weights || {};
            if (persona === 'pg') return (w.playmaking_vision || 0) * 2 + (w.on_ball_creation || 0) - (w.rebounding_physicality || 0);
            if (persona === '3d') return (w.three_pt_spacing || 0) * 1.8 + (w.perimeter_defense || 0) * 1.8 - (w.on_ball_creation || 0);
            return (w.rim_protection || 0) * 2 + (w.rebounding_physicality || 0) * 2 - (w.three_pt_spacing || 0);
          };
          return score(b) - score(a);
        });
        next[id] = opts.map((o) => o.key);
      } else if (item.type === 'playbook_choice' || item.type === 'choice') {
        const opts = [...(item.options || [])];
        opts.sort((a, b) => {
          const score = (o: any) => {
            const w = o.weights || {};
            if (persona === 'pg') return (w.playmaking_vision || 0) * 2 + (w.on_ball_creation || 0);
            if (persona === '3d') return (w.three_pt_spacing || 0) * 1.8 + (w.perimeter_defense || 0) * 1.8;
            return (w.rim_protection || 0) * 2 + (w.rebounding_physicality || 0) * 2;
          };
          return score(b) - score(a);
        });
        next[id] = opts[0].key;
      } else {
        const w = item.weights || {};
        let raw = 0;
        if (persona === 'pg') raw = (w.playmaking_vision || 0) * 2 + (w.on_ball_creation || 0) - (w.rebounding_physicality || 0);
        else if (persona === '3d') raw = (w.three_pt_spacing || 0) * 1.8 + (w.perimeter_defense || 0) * 1.8 - (w.on_ball_creation || 0);
        else raw = (w.rim_protection || 0) * 2 + (w.rebounding_physicality || 0) * 2 - (w.three_pt_spacing || 0);
        if (item.reverse) raw = -raw;
        next[id] = raw > 0.8 ? 5 : raw > 0.1 ? 4 : raw < -0.8 ? 1 : raw < -0.1 ? 2 : 3;
      }
    }
    setAnswers((previous) => ({ ...previous, ...next }));
    evaluate(next, eraFilter);
  };

  if (!quizData || !q) {
    return <SkeletonLoader label={t('Loading 100 interactive playbook & hoop-identity questions...', '正在加载 100 道战术板与球风测试题...')} />;
  }

  // === RESULTS VIEW ===
  if (result) {
    const radarData = Object.keys(result.user_dna).map((dim) => ({
      dim: t(result.dim_labels[dim]?.en || dim, result.dim_labels[dim]?.zh || dim),
      YOU: result.user_dna[dim],
      Match1: result.top_matches[0]?.dna[dim] ?? 50,
    }));

    return (
      <div className="space-y-6">
        <div className="rounded-2xl border border-amber-500/40 bg-gradient-to-br from-amber-500/15 via-[#0c1322] to-cyan-500/10 p-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-amber-300">
              <Trophy className="w-4 h-4" />
              {t('Your Playstyle DNA Archetype', '你的专属球风 DNA 模板')} · {result.answered_count}/{result.total_questions}
            </div>
            <h1 className="text-2xl sm:text-3xl font-black text-white">
              {t(result.archetype_en, result.archetype_zh)}
            </h1>
            <p className="text-sm text-slate-200 max-w-2xl">
              {t(result.description_en, result.description_zh)}
            </p>
            <div className="text-xs text-emerald-300 pt-1">
              {t(
                `Matched strictly against ${result.pool_size} Stable NBA Starters (≥2 seasons, 26+ MPG)`,
                `仅匹配 ${result.pool_size} 名稳定 NBA 首发球员（≥2赛季场均26+分钟）`
              )}
              <InfoTip term="stable_starters" />
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <select
              aria-label={t('Comparison era', '比较年代')}
              value={eraFilter}
              onChange={(e) => {
                setEraFilter(e.target.value);
                evaluate(answers, e.target.value);
              }}
              className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs font-semibold text-white cursor-pointer"
            >
              <option value="all">{t('All Stable Starters (1990–27)', '全部稳定首发 (1990–27)')}</option>
              <option value="active">{t('Active Starters (2026–27)', '现役稳定首发 (2026–27)')}</option>
              <option value="2020s">{t('2020s Starters', '2020年代首发')}</option>
              <option value="2010s">{t('2010s Starters', '2010年代首发')}</option>
              <option value="2000s">{t('2000s Starters', '2000年代首发')}</option>
              <option value="1990s">{t('1990s Starters', '1990年代首发')}</option>
            </select>
            <ShareCardExport result={result} />
            <button
              onClick={() => setResult(null)}
              className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white cursor-pointer"
            >
              {t('Back to Questions', '返回答题')}
            </button>
          </div>
        </div>

        {!result.top_matches.length && <div className="rounded-xl border border-slate-800 bg-[#0c1322] p-5 text-sm text-slate-400">
          {t('No eligible comparisons in this era. Choose another era.', '该年代暂无符合条件的对比球员，请选择其他年代。')}
        </div>}
        {/* Top 3 Stable NBA Starter Matches Podium */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {result.top_matches.map((m) => (
            <div
              key={m.player_id}
              className={`lift-card rounded-2xl border p-5 space-y-4 ${
                m.rank === 1
                  ? 'border-amber-400/60 bg-gradient-to-b from-amber-500/12 to-[#0c1322]'
                  : 'border-slate-800 bg-[#0c1322]'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className={`px-2.5 py-0.5 rounded-full text-xs font-black ${m.rank === 1 ? 'bg-amber-500 text-slate-950' : 'bg-slate-800 text-slate-200'}`}>
                  #{m.rank} {t('MATCH', '匹配')}
                </span>
                <span className="text-xl font-black font-mono text-cyan-300 tabular-nums">
                  {m.match_pct.toFixed(1)}%
                </span>
              </div>

              <div className="flex items-center gap-3">
                <PlayerAvatar playerId={m.player_id} src={m.headshot_url} name={m.full_name} size={64} rounded="2xl" />
                <div className="min-w-0">
                  <div className="text-lg font-black text-white truncate">{m.full_name}</div>
                  <div className="text-xs text-slate-400">
                    {m.position} · {m.prime_years} · {t(`${m.starter_seasons_hist} starter yrs`, `${m.starter_seasons_hist}个首发季`)}
                  </div>
                  <div className="text-[11px] text-amber-300 leading-tight">{t(m.archetype_en, m.archetype_zh)}</div>
                </div>
              </div>

              <div className="grid grid-cols-4 gap-1.5 text-center bg-slate-900/70 rounded-xl p-2 tabular-nums">
                <div><div className="text-[10px] text-slate-400">PPG</div><div className="text-xs font-bold">{m.prime_stats.ppg}</div></div>
                <div><div className="text-[10px] text-slate-400">RPG</div><div className="text-xs font-bold">{m.prime_stats.rpg}</div></div>
                <div><div className="text-[10px] text-slate-400">APG</div><div className="text-xs font-bold">{m.prime_stats.apg}</div></div>
                <div><div className="text-[10px] text-slate-400">TS%</div><div className="text-xs font-bold">{m.prime_stats.ts_pct}%</div></div>
              </div>

              <div className="space-y-1.5">
                <div className="text-[11px] font-bold text-emerald-400 uppercase tracking-wider">
                  {t('Shared Playstyle DNA', '共同球风基因')}
                </div>
                {m.shared_traits.map((st) => (
                  <div key={st.dim} className="flex justify-between text-xs bg-emerald-500/8 border border-emerald-500/20 rounded-lg px-2.5 py-1.5">
                    <span className="text-slate-200">{t(st.label_en, st.label_zh)}</span>
                    <span className="font-mono text-emerald-300">{st.user_score.toFixed(0)} vs {st.player_score.toFixed(0)}</span>
                  </div>
                ))}
              </div>

              <button
                onClick={() => onSelectPlayer(m.player_id)}
                className="w-full py-2 rounded-xl bg-slate-800 hover:bg-amber-500 hover:text-slate-950 text-xs font-bold text-white transition-colors cursor-pointer"
              >
                {t('Open Player Projection Lab', '查看该球员完整数据与预测')}
              </button>
            </div>
          ))}
        </div>

        {/* 10D Radar Overlay */}
        {result.top_matches.length > 0 && (
        <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-5">
          <h3 className="text-sm font-bold text-white mb-2">
            {t(
              `10-Dimension Playstyle DNA Overlay (YOU vs. ${result.top_matches[0]?.full_name})`,
              `10维球风 DNA 雷达对比（你 vs. ${result.top_matches[0]?.full_name}）`
            )}
          </h3>
          <div className="w-full h-[360px]">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData}>
                <PolarGrid stroke="var(--lab-chart-grid)" />
                <PolarAngleAxis dataKey="dim" tick={{ fill: 'var(--lab-chart-axis)', fontSize: 11 }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: 'var(--lab-chart-axis)', fontSize: 10 }} />
                <Radar name={t('YOU', '你')} dataKey="YOU" stroke="#f59e0b" fill="#f59e0b" fillOpacity={0.35} strokeWidth={2.5} animationDuration={450} />
                <Radar
                  name={result.top_matches[0]?.full_name || '#1 Match'}
                  dataKey="Match1"
                  stroke="#38bdf8"
                  fill="#38bdf8"
                  fillOpacity={0.22}
                  strokeWidth={2.2}
                  animationDuration={450}
                />
                <Legend />
                <Tooltip content={(props) => <SeriesTooltip {...props} />} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>)}
      </div>
    );
  }

  // === QUIZ VIEW ===
  const currentAnswer = answers[String(q.id)];
  const totalInMode = questions.length || 100;
  const progressPct = (answeredCount / totalInMode) * 100;
  const nextUnanswered = questions.findIndex((item) => !isAnswered(item, answers[String(item.id)]));

  return (
    <div className="quiz-page space-y-5">
      {/* Header + Progress + Demo Fill */}
      <div className="quiz-session rounded-2xl border border-slate-800 bg-[#0c1322] p-4 space-y-3">
        <div className="quiz-extra flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-black text-white flex items-center gap-2">
              <Compass className="w-5 h-5 text-amber-400" />
              {t('100-Question Playbook & Playstyle DNA Test', '100 题战术板与实战球风 DNA 测试')}
            </h1>
            <Explanation label={t('Playbook', '战术板')} className="block text-xs text-slate-400">
              {t(
                'Zero NBA trivia required. Read 24 animated 10-player plays, rank your priorities, and match to 3 Stable NBA Starters.',
                '无需任何 NBA 知识！阅读 24 套动态 10 人战术板、排序你的球场优先级，匹配最契合的 3 位稳定 NBA 首发。'
              )}
            </Explanation>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div role="group" aria-label={t('Question count', '题目数量')} className="flex rounded-lg bg-slate-900 p-0.5 border border-slate-700 text-[11px]">
              <button
                onClick={() => {
                  setQuizMode('full');
                  setCurrentIdx(0);
                  setHoverOpt(null);
                  setNavigatorOpen(false);
                }}
                aria-pressed={quizMode === 'full'}
                disabled={evaluating}
                className={`px-2 py-1 rounded cursor-pointer ${
                  quizMode === 'full' ? 'bg-amber-500 text-slate-950 font-black' : 'text-slate-400'
                }`}
              >
                {t('Full 100Q', '完整 100 题')}
              </button>
              <button
                onClick={() => {
                  setQuizMode('balanced');
                  setCurrentIdx(0);
                  setHoverOpt(null);
                  setNavigatorOpen(false);
                }}
                aria-pressed={quizMode === 'balanced'}
                disabled={evaluating}
                className={`px-2 py-1 rounded cursor-pointer transition-colors ${
                  quizMode === 'balanced' ? 'bg-amber-500 text-slate-950 font-black' : 'text-slate-400 hover:text-white'
                }`}
              >
                {t('Balanced 50Q', '均衡 50 题')}
              </button>
              <button
                onClick={() => {
                  setQuizMode('express');
                  setCurrentIdx(0);
                  setHoverOpt(null);
                  setNavigatorOpen(false);
                }}
                aria-pressed={quizMode === 'express'}
                disabled={evaluating}
                className={`px-2 py-1 rounded cursor-pointer ${
                  quizMode === 'express' ? 'bg-cyan-500 text-slate-950 font-black' : 'text-slate-400'
                }`}
              >
                {t('Express 30Q', '极速 30 题')}
              </button>
            </div>
            <span className="text-[11px] text-slate-400 flex items-center gap-1">
              <Wand2 className="w-3.5 h-3.5 text-cyan-400" /> {t('Demo:', '体验:')}
            </span>
            <button onClick={() => quickDemoFill('pg')} className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[11px] text-cyan-300 cursor-pointer">
              {t('Floor General', '球场大脑')}
            </button>
            <button onClick={() => quickDemoFill('3d')} className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[11px] text-emerald-300 cursor-pointer">
              {t('3&D Wing', '3D 侧翼')}
            </button>
            <button onClick={() => quickDemoFill('big')} className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[11px] text-amber-300 cursor-pointer">
              {t('Rim Big', '护框内线')}
            </button>
            <button
              onClick={() => {
                setAnswers({});
                setCurrentIdx(0);
                setHoverOpt(null);
              }}
              className="p-1.5 rounded bg-slate-800 hover:bg-rose-500/30 text-slate-400 cursor-pointer"
              title={t('Reset all answers', '清空重做')}
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
          <span className="section-label">{t('Playbook session', '战术答题')}</span>
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" className="quiz-control" aria-pressed={focusMode}
              onClick={() => onFocusModeChange(!focusMode)}>
              {focusMode ? <Minimize2 className="w-4 h-4" aria-hidden="true" /> : <Maximize2 className="w-4 h-4" aria-hidden="true" />}
              {focusMode ? t('Exit focus', '退出专注') : t('Focus mode', '专注模式')}
            </button>
            <button type="button" className="quiz-control" aria-pressed={autoAdvance}
              title={t('Automatically advance after scale or single-choice answers', '单选或评分后自动跳转下一题')}
              onClick={() => setAutoAdvance((prev) => !prev)}>
              <Zap className="w-4 h-4" aria-hidden="true" />
              {t('Auto-advance', '自动下一题')} · {autoAdvance ? t('On', '开') : t('Off', '关')}
            </button>
            <button type="button" className="quiz-control" aria-expanded={navigatorOpen} aria-controls="quiz-navigator"
              onClick={() => setNavigatorOpen((prev) => !prev)}>
              <Grid3X3 className="w-4 h-4" aria-hidden="true" />
              {t('Questions', '题目导航')} {answeredCount}/{totalInMode}
            </button>
          </div>
        </div>
        <div className="space-y-1.5">
          <div className="flex justify-between text-xs">
            <span className="text-slate-300 font-semibold">
              {t(`Progress: ${answeredCount} / ${totalInMode} answered`, `进度：已完成 ${answeredCount} / ${totalInMode} 题`)}
            </span>
            <span className="font-mono text-amber-400">{progressPct.toFixed(0)}%</span>
          </div>
          <div className="h-2 rounded-full bg-slate-800 overflow-hidden" role="progressbar"
            aria-label={t('Questions answered', '已答题目')} aria-valuemin={0} aria-valuemax={totalInMode} aria-valuenow={answeredCount}>
            <div className="h-full bg-gradient-to-r from-amber-500 to-cyan-400" style={{ transform: `scaleX(${progressPct / 100})` }} />
          </div>
        </div>

        <div id="quiz-navigator" hidden={!navigatorOpen}>
          {navigatorOpen && (
            <div className="space-y-3 rounded-xl border border-slate-700 bg-slate-900/60 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400">
                  <span className="inline-flex gap-1 items-center"><Check className="w-3.5 h-3.5 text-emerald-400" />{t('Answered', '已答')}</span>
                  <span className="inline-flex gap-1 items-center"><span className="w-3.5 h-3.5 border border-slate-500 rounded" />{t('Unanswered', '未答')}</span>
                  <span className="inline-flex gap-1 items-center"><span className="w-3.5 h-3.5 border-2 border-amber-400 rounded" />{t('Current', '当前')}</span>
                </div>
                {nextUnanswered >= 0 && <button onClick={() => goTo(nextUnanswered)} className="quiz-control">{t('First unanswered', '跳至首道未答题')}</button>}
              </div>
              <div className="quiz-grid">
                {questions.map((item, idx) => {
                  const answered = isAnswered(item, answers[String(item.id)]);
                  return (
                    <button key={item.id} type="button" onClick={() => goTo(idx)} data-answered={answered}
                      aria-current={idx === currentIdx ? 'step' : undefined}
                      aria-label={t(`Question ${item.id} · ${answered ? 'Answered' : 'Unanswered'}`, `第 ${item.id} 题 · ${answered ? '已答' : '未答'}`)}
                      className="flex items-center justify-center gap-0.5">
                      {item.id}{answered && <Check className="w-3 h-3" aria-hidden="true" />}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        {/* Chapter Jumper (Full mode) */}
        {quizMode === 'full' && (
          <div className="quiz-extra flex flex-wrap gap-1.5 pt-1">
            {quizData.chapters.map((ch) => {
              const active = q.chapter === ch.id;
              return (
                <button
                  key={ch.id}
                  onClick={() => goTo(ch.range[0] - 1)}
                  className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold cursor-pointer transition-colors ${
                    active
                      ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                      : 'bg-slate-900 text-slate-400 border border-slate-800 hover:text-white'
                  }`}
                >
                  {t(ch.en, ch.zh)}
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Question Card */}
      <div className="quiz-question rounded-2xl border border-slate-800 bg-[#0c1322] p-5 sm:p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-1 rounded-lg bg-amber-500 text-slate-950 font-black text-xs">
              {quizMode !== 'full' ? `#${currentIdx + 1}/${totalInMode} (Q${q.id})` : `Q${q.id} / 100`}
            </span>
            <span className="px-2 py-0.5 rounded bg-slate-800 text-[11px] font-semibold text-cyan-300">
              {q.type === 'playbook_order'
                ? t('Animated Playbook · Rank Order', '动态战术板 · 顺序排序')
                : q.type === 'playbook_choice'
                ? t('Animated Playbook · Live Reaction', '动态战术板 · 实战反应')
                : q.type === 'order'
                ? t('Priority Ordering', '优先级排序')
                : q.type === 'choice'
                ? t('Style Choice', '球风单选')
                : t('1–5 Tendency Scale', '1–5 倾向评分')}
            </span>
          </div>
          <span className="text-xs font-semibold text-slate-400">{t(q.title_en, q.title_zh)}</span>
        </div>

        <h2 ref={promptRef} tabIndex={-1} className="text-base sm:text-lg font-bold text-white leading-snug">
          <span key={q.id} className="quiz-prompt-in">{t(q.prompt_en, q.prompt_zh)}</span>
        </h2>

        <Explanation key={q.id} label={t('Keyboard shortcuts', '键盘快捷键')} className="block">
          <span className="quiz-keys flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-slate-400">
          {q.type === 'scale' && <span><kbd>1–5</kbd> {t('Rate', '评分')}</span>}
          {(q.type === 'choice' || q.type === 'playbook_choice') && <span><kbd>A–D</kbd> {t('Choose', '选择')}</span>}
          <span><kbd>←</kbd> <kbd>→</kbd> {t('Previous / next', '上一题 / 下一题')}</span>
          {q.playbook && <span><kbd>{t('Space', '空格')}</kbd> {t('Play / pause', '播放 / 暂停')}</span>}
          </span>
        </Explanation>

        <div className={q.playbook ? 'quiz-play-grid' : 'space-y-3'}>
        {/* Animated 10-Player Playbook Court */}
        {q.playbook && (
          <PlaybookCourt key={q.id} questionId={q.id} playbook={q.playbook} highlightOption={hoverOpt}
            playing={courtPlaying} setPlaying={setCourtPlaying} active={active}
            shortcutsEnabled={shortcutsEnabled && !navigatorOpen && !evaluating} />
        )}

        <div key={`answers-${q.id}`} className="quiz-answer-in min-w-0 space-y-3">
        {/* Answer Input by Question Type */}
        {(q.type === 'playbook_order' || q.type === 'order') && q.options && (
          <OrderRanker
            options={q.options}
            value={Array.isArray(currentAnswer) ? currentAnswer : []}
            onChange={(nextOrder) => setAnswer(q.id, nextOrder)}
            onHoverOption={setHoverOpt}
          />
        )}

        {(q.type === 'playbook_choice' || q.type === 'choice') && q.options && (
          <div className="quiz-choices grid grid-cols-1 sm:grid-cols-2 gap-3">
            {q.options.map((opt) => {
              const selected = currentAnswer === opt.key;
              return (
                <button
                  key={opt.key}
                  aria-pressed={selected}
                  onClick={() => setAnswer(q.id, opt.key)}
                  onMouseEnter={() => setHoverOpt(opt.key)}
                  onMouseLeave={() => setHoverOpt(null)}
                  onFocus={() => setHoverOpt(opt.key)}
                  onBlur={() => setHoverOpt(null)}
                  className={`text-left p-4 rounded-xl border transition-all flex items-start gap-3 cursor-pointer ${
                    selected
                      ? 'border-amber-400 bg-amber-500/15 shadow-md'
                      : 'border-slate-700/80 bg-slate-900/60 hover:border-cyan-500/50 hover:bg-slate-800/70'
                  }`}
                >
                  <span
                    className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs font-black shrink-0 ${
                      selected ? 'bg-amber-500 text-slate-950' : 'bg-slate-800 text-slate-300'
                    }`}
                  >
                    {opt.key}
                  </span>
                  <span className="text-sm text-slate-100 leading-snug">{t(opt.en, opt.zh)}</span>
                </button>
              );
            })}
          </div>
        )}

        {q.type === 'scale' && (
          <div className="quiz-choices grid grid-cols-1 sm:grid-cols-5 gap-2.5">
            {SCALE_LABELS.map((sl) => {
              const selected = currentAnswer === sl.v;
              return (
                <button
                  key={sl.v}
                  aria-pressed={selected}
                  onClick={() => setAnswer(q.id, sl.v)}
                  className={`p-3.5 rounded-xl border text-center transition-all cursor-pointer ${
                    selected
                      ? 'border-amber-400 bg-amber-500/20 text-amber-200 font-bold'
                      : 'border-slate-700/80 bg-slate-900/60 text-slate-300 hover:border-cyan-500/50'
                  }`}
                >
                  <div className="text-lg font-black font-mono mb-1">{sl.v}</div>
                  <div className="text-[11px] leading-tight">{t(sl.en, sl.zh)}</div>
                </button>
              );
            })}
          </div>
        )}
        </div>
        </div>

        {/* Navigation Footer */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-slate-800">
          <button
            disabled={currentIdx === 0}
            onClick={() => goTo(currentIdx - 1)}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 disabled:opacity-35 text-sm font-semibold text-white cursor-pointer"
          >
            <ChevronLeft className="w-4 h-4" />
            {t('Previous', '上一题')}
          </button>

          <button
            onClick={() => evaluate(answers, eraFilter)}
            disabled={answeredCount < 5 || evaluating}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-400 hover:to-orange-400 text-slate-950 font-black text-sm disabled:opacity-40 cursor-pointer"
          >
            <Sparkles className="w-4 h-4" />
            {evaluating
              ? t('Matching...', '匹配计算中...')
              : t(
                  answeredCount >= totalInMode
                    ? 'Reveal Top 3 NBA Starters'
                    : `Calculate Matches (${answeredCount}/${totalInMode})`,
                  answeredCount >= totalInMode
                    ? '揭晓最匹配 3 位首发'
                    : `立即计算匹配（${answeredCount}/${totalInMode}）`
                )}
          </button>

          <button
            disabled={currentIdx >= questions.length - 1}
            onClick={() => goTo(currentIdx + 1)}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-35 text-sm font-semibold text-white cursor-pointer"
          >
            {t('Next', '下一题')}
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
