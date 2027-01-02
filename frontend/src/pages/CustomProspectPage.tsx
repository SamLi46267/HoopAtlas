import { prospects as PRESETS } from '../api/scenarios.json';
import { useEffect, useRef, useState } from 'react';
import { ModelPicker, useForecast } from '../components/ForecastSettings';
import { ArrowRight, BookmarkPlus, Trash2, UserPlus, Zap } from 'lucide-react';
import { api } from '../api/client';
import type { CustomProspectResponse, ForecastModel, HistoricalComp, SummaryStats } from '../types';
import { useLang } from '../i18n/LanguageContext';
import { ProjectionFanChart } from '../components/ProjectionFanChart';
import { Explanation, InfoTip } from '../components/InfoTip';
import { SkeletonLoader } from '../components/SkeletonLoader';
import { PlayerAvatar } from '../components/PlayerAvatar';
import { AgentReviewButton, type ReviewHandler } from '../components/AgentReviewButton';
import { LengthInputs, UnitPicker, useMeasurements } from '../components/MeasurementSettings';
import { CM_PER_INCH } from '../api/measurements';

interface CustomProspectPageProps {
  summary: SummaryStats | null;
  onSelectPlayer: (playerId: string) => void;
  onReview?: ReviewHandler;
}

interface SavedProspect {
  id: string;
  name: string;
  level: string;
  peakImpact: number;
  nbaPpg: number;
}

export function CustomProspectPage({ summary, onSelectPlayer, onReview }: CustomProspectPageProps) {
  const { t } = useLang();
  const { units, metric } = useMeasurements();
  const { model } = useForecast();
  const formRef = useRef<HTMLFormElement>(null);
  const [revision, setRevision] = useState(0);
  const [presetRevision, setPresetRevision] = useState(0);
  const [form, setForm] = useState<Record<string, any>>(PRESETS[0].data);
  const [evaluation, setEvaluation] = useState<{ payload: typeof form; model: ForecastModel; result: CustomProspectResponse } | null>(null);
  const result = evaluation?.result;
  const [showCareer, setShowCareer] = useState(false);
  const [selectedComp, setSelectedComp] = useState<HistoricalComp | null>(null);
  const overlayComp = result?.projection.comps.find(comp =>
    comp.player_id === selectedComp?.player_id && comp.comp_season === selectedComp.comp_season) ?? null;
  const [status, setStatus] = useState<'updating' | 'ready' | 'invalid' | 'failed'>('updating');
  const current = status === 'ready' && evaluation?.payload === form && evaluation.model === model;
  const loading = status === 'updating' || (status === 'ready' && !current);
  const [saved, setSaved] = useState<SavedProspect[]>(() => {
    try {
      return JSON.parse(localStorage.getItem('nba_lab_saved_prospects') || '[]');
    } catch {
      return [];
    }
  });

  const compLevels = summary?.competition_levels || [
    { key: 'hs_standard', label_en: 'High School (Standard Varsity)', label_zh: '高中校队（常规联赛）' },
    { key: 'hs_elite', label_en: 'High School (Elite National / EYBL / Prep)', label_zh: '精英高中 / EYBL / 全美预科' },
    { key: 'ote', label_en: 'Overtime Elite (OTE)', label_zh: 'Overtime Elite (OTE)' },
    { key: 'ncaa_mid', label_en: 'NCAA Mid-Major', label_zh: 'NCAA 中小联盟' },
    { key: 'ncaa_high', label_en: 'NCAA High-Major (Power Conferences)', label_zh: 'NCAA 强力联盟（Power 5）' },
    { key: 'gleague', label_en: 'NBA G League', label_zh: 'NBA 发展联盟 (G League)' },
    { key: 'euro_intl', label_en: 'EuroLeague / Top International', label_zh: '欧冠 / 顶级国际联赛' },
    { key: 'nba', label_en: 'NBA (Direct / Hypothetical)', label_zh: 'NBA（直接输入 / 假设）' },
  ];

  useEffect(() => {
    if (!formRef.current?.checkValidity() || typeof form.height_in !== 'number' || form.height_in < 67 || form.height_in > 90
      || typeof form.wingspan_in !== 'number' || form.wingspan_in < 68 || form.wingspan_in > 98) {
      setStatus('invalid');
      return;
    }
    let active = true;
    setStatus('updating');
    const timer = window.setTimeout(() => {
      api.evaluateProspect(form, model).then((response) => {
        if (!active) return;
        setEvaluation({ payload: form, model, result: response });
        setStatus('ready');
      }).catch(() => {
        if (active) setStatus('failed');
      });
    }, 350);
    return () => { active = false; window.clearTimeout(timer); };
  }, [form, model, revision]);

  const handleSave = () => {
    if (!result || !current) return;
    const next: SavedProspect[] = [
      {
        id: String(Date.now()),
        name: result.input_summary.name,
        level: t(result.competition_label_en, result.competition_label_zh),
        peakImpact: result.projection.peak_impact_projected,
        nbaPpg: result.translated_rookie_stats.ppg,
      },
      ...saved,
    ].slice(0, 8);
    setSaved(next);
    try {
      localStorage.setItem('nba_lab_saved_prospects', JSON.stringify(next));
    } catch {
      // ignore
    }
  };

  const updateField = (k: string, v: any) => setForm((prev) => ({ ...prev, [k]: v }));
  const numericField = (key: string, value: string) => updateField(key, value === '' ? '' : Number(value));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-black text-white flex items-center gap-2">
            <UserPlus className="w-5 h-5 text-amber-400" />
            {t('Custom Prospect Evaluator (HS / NCAA / Int’l → NBA)', '自定义新秀评估器（高中 / NCAA / 国际 → NBA）')}
          </h1>
          <Explanation label={t('Custom Prospect', '自定义新秀')} className="block text-xs text-slate-400 mt-0.5">
            {t(
              'Choose a preset or enter your own stats. We translate pre-NBA stats to a rookie baseline and project 10 years forward.',
              '选择预设或输入自定义数据。模型将其换算为 NBA 新秀基准，再预测未来 10 年发展轨迹。'
            )}
          </Explanation>
        </div>

        <div className="flex flex-wrap gap-2">
          <ModelPicker />
          {PRESETS.map((pr) => (
            <button
              key={pr.name}
              onClick={() => {
                setForm({ ...pr.data });
                setPresetRevision(value => value + 1);
              }}
              className="px-2.5 py-1.5 rounded-lg border border-slate-700 bg-slate-900 hover:border-amber-400 text-[11px] font-semibold text-slate-200 cursor-pointer"
            >
              {t(pr.name, pr.name_zh)}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Input Form */}
        <form ref={formRef} onSubmit={(event) => { event.preventDefault(); setRevision(value => value + 1); }}
          className="min-w-0 lg:col-span-5 rounded-2xl border border-slate-800 bg-[#0c1322] p-5 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div className="col-span-2">
              <label className="text-[11px] text-slate-400">{t('Prospect Name', '球员姓名')}</label>
              <input
                aria-label={t('Prospect Name', '球员姓名')}
                required maxLength={80}
                value={form.name}
                onChange={(e) => updateField('name', e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
              />
            </div>

            <div className="col-span-2">
              <label className="text-[11px] text-slate-400">{t('Competition Level', '当前联赛级别')}</label>
              <select
                aria-label={t('Competition Level', '当前联赛级别')}
                value={form.competition_level}
                onChange={(e) => updateField('competition_level', e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white"
              >
                {compLevels.map((c) => (
                  <option key={c.key} value={c.key}>
                    {t(c.label_en, c.label_zh)}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-[11px] text-slate-400">{t('Age', '年龄')}</label>
              <input aria-label={t('Age', '年龄')} required type="number" min={16} max={26} value={form.age} onChange={(e) => numericField('age', e.target.value)} className="w-full mt-1 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white" />
            </div>
            <div>
              <label className="text-[11px] text-slate-400">{t('Position', '位置')}</label>
              <select aria-label={t('Position', '位置')} value={form.pos_group} onChange={(e) => updateField('pos_group', e.target.value)} className="w-full mt-1 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white">
                <option value="G">{t('Guard (G)', '后卫 (G)')}</option>
                <option value="W">{t('Wing (W)', '侧翼 (W)')}</option>
                <option value="B">{t('Big (B)', '内线 (B)')}</option>
              </select>
            </div>
            <div className="col-span-2"><UnitPicker /></div>
            <div className="min-w-0">
              <label className="text-[11px] text-slate-400">{t('Height', '身高')}</label>
              <LengthInputs key={`height-${units}-${presetRevision}`} label={t('Height', '身高')} min={67} max={90} value={form.height_in} onChange={value => updateField('height_in', value)} />
            </div>
            <div className="min-w-0">
              <label className="text-[11px] text-slate-400">{t('Wingspan', '臂展')}</label>
              <InfoTip term="ape_index" />
              <LengthInputs key={`wingspan-${units}-${presetRevision}`} label={t('Wingspan', '臂展')} min={68} max={98} value={form.wingspan_in} onChange={value => updateField('wingspan_in', value)} />
            </div>
            <div className="col-span-2 flex items-center justify-between text-xs text-slate-400 border border-slate-700/60 bg-slate-900/50 rounded-lg px-3 py-2">
              <span>{t('Ape Index (wingspan − height)', '臂展差（臂展 − 身高）')}</span>
              <span className="font-mono font-semibold text-cyan-300 tabular-nums">{form.height_in === '' || form.wingspan_in === '' ? '—' : `${form.wingspan_in >= form.height_in ? '+' : ''}${((form.wingspan_in - form.height_in) * (metric ? CM_PER_INCH : 1)).toFixed(1)} ${metric ? t('cm', '厘米') : t('in', '英寸')}`}</span>
            </div>
          </div>

          {/* Box Stats */}
          <div className="border-t border-slate-800 pt-3">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 mb-2">
              {t('Per-Game Stats & Shooting Splits', '场均基础数据与命中率')}
            </div>
            <div className="grid grid-cols-3 gap-2.5">
              {[
                { k: 'ppg', l: 'PPG', max: 55 }, { k: 'rpg', l: 'RPG', max: 25 }, { k: 'apg', l: 'APG', max: 18 },
                { k: 'spg', l: 'SPG', max: 7 }, { k: 'bpg', l: 'BPG', max: 8 }, { k: 'tov', l: 'TOV', max: 10 },
                { k: 'fg_pct', l: 'FG%', min: 20, max: 80 }, { k: 'fg3_pct', l: '3P%', max: 65 }, { k: 'ft_pct', l: 'FT%', min: 30, max: 98 },
              ].map((f) => (
                <div key={f.k}>
                  <label className="text-[10px] text-slate-400">{f.l}</label>
                  <input
                    aria-label={f.l}
                    required min={f.min ?? 0} max={f.max}
                    type="number"
                    step={0.1}
                    value={form[f.k]}
                    onChange={(e) => numericField(f.k, e.target.value)}
                    className="w-full mt-0.5 px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white tabular-nums"
                  />
                </div>
              ))}
            </div>
          </div>

          {/* Scouting Sliders */}
          <div className="border-t border-slate-800 pt-3 space-y-2.5">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              {t('Scouting Trait Multipliers (1–10)', '球探天赋评分微调 (1–10)')}
            </div>
            {[
              { k: 'athleticism', en: 'Athleticism', zh: '运动爆发力' },
              { k: 'defense_versatility', en: 'Defense Versatility', zh: '防守换防弹性' },
              { k: 'shot_creation', en: 'Self-Creation', zh: '自主创造投篮' },
              { k: 'bbiq', en: 'Basketball IQ', zh: '球商与阅读' },
            ].map((sl) => (
              <div key={sl.k} className="space-y-0.5">
                <div className="flex justify-between text-xs">
                  <span className="text-slate-300">{t(sl.en, sl.zh)}</span>
                  <span className="font-mono font-bold text-amber-300">{form[sl.k]}</span>
                </div>
                <input
                  aria-label={t(sl.en, sl.zh)}
                  type="range"
                  min={1}
                  max={10}
                  step={0.5}
                  value={form[sl.k]}
                  onChange={(e) => updateField(sl.k, Number(e.target.value))}
                  className="w-full accent-amber-400 cursor-pointer"
                />
              </div>
            ))}
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-400 hover:to-orange-400 text-slate-950 font-black text-sm flex items-center justify-center gap-2 transition-all cursor-pointer disabled:opacity-50"
          >
            <Zap className="w-4 h-4" />
            <span>{loading ? t('Projecting...', '预测计算中...') : t('Translate & Project NBA Career', '换算并预测未来 10 年 NBA 发展')}</span>
          </button>
        </form>

        {/* Results Pane */}
        <div className="lg:col-span-7 min-w-0 space-y-5">
          <div role="status" className="flex items-center gap-2 text-xs font-semibold text-slate-300">
            <span className={`h-2 w-2 rounded-full ${loading ? 'bg-amber-400 animate-pulse motion-reduce:animate-none' : current ? 'bg-emerald-400' : 'bg-rose-400'}`} />
            {loading ? t('Updating projections & comps…', '正在更新预测与对比球员…')
              : status === 'invalid' ? t('Complete valid inputs to update', '请输入有效数据以更新')
              : status === 'failed' ? t('Update failed — try again', '更新失败，请重试')
              : t('Live results', '实时预测')}
            {!current && result && <span className="text-slate-400">· {t('Previous result', '上次结果')}</span>}
          </div>
          {status === 'failed' && (
            <div role="alert" className="rounded-2xl border border-rose-500/40 bg-rose-500/10 p-5 text-sm text-rose-200">
              {t('Could not evaluate the prospect. Check your inputs and try again.', '无法评估新秀，请检查输入后重试。')}
            </div>
          )}
          {loading && !result ? (
            <SkeletonLoader label={t('Running prospect translation and projection...', '正在换算新秀数据并计算预测...')} />
          ) : !result ? (
            <div className="rounded-2xl border border-dashed border-slate-700 bg-[#0c1322]/60 p-12 text-center space-y-3">
              <UserPlus className="w-10 h-10 text-amber-400/60 mx-auto" />
              <div className="text-sm text-slate-300 font-semibold">
                {t('Click a preset above or submit your prospect stats to generate a full 10-year NBA projection.', '点击上方预设模板或提交自定义球员数据，即可生成完整 10 年 NBA 发展预测。')}
              </div>
            </div>
          ) : (
            <>
              {/* Input -> Translated NBA Rookie Bridge */}
              <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="text-xs text-amber-400 font-bold uppercase tracking-wider">
                      {t(result.competition_label_en, result.competition_label_zh)} → NBA Rookie Yr 1
                    </div>
                    <h2 className="text-lg font-black text-white">{result.input_summary.name}</h2>
                    {result.projection.web_approximation && (
                      <div className="flex items-center gap-1 text-xs font-medium text-cyan-300">
                        {t('Browser estimate', '浏览器近似预测')}
                        <Explanation label={t('Browser estimate', '浏览器近似预测')}>
                          {t('Rookie statistics use the same translation formulas as the local app. Career curves and comparisons are approximated from 144 synthetic profiles evaluated by the selected model; exact inference requires the local app.', '新秀数据使用与本地版相同的换算公式。生涯曲线与对比球员基于所选模型计算的 144 个合成球员样本近似估算；精确推理需使用本地版。')}
                        </Explanation>
                      </div>
                    )}
                  </div>
                  {onReview && <AgentReviewButton disabled={!current} onClick={() => onReview({ source: 'prospect',
                    title: result.input_summary.name, evidence: { requested_model: model, submitted: evaluation?.payload, evaluation: result } })} />}
                  <button
                    onClick={handleSave}
                    disabled={!current}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
                  >
                    <BookmarkPlus className="w-3.5 h-3.5 text-cyan-400" />
                    {t('Save to Tray', '加入对比栏')}
                  </button>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-11 gap-2 items-center">
                  <div className="sm:col-span-5 rounded-xl bg-slate-900/70 border border-slate-800 p-3 grid grid-cols-3 gap-2 text-center tabular-nums">
                    <div><div className="text-[10px] text-slate-400">PPG</div><div className="font-bold">{result.input_summary.ppg.toFixed(1)}</div></div>
                    <div><div className="text-[10px] text-slate-400">RPG</div><div className="font-bold">{result.input_summary.rpg.toFixed(1)}</div></div>
                    <div><div className="text-[10px] text-slate-400">APG</div><div className="font-bold">{result.input_summary.apg.toFixed(1)}</div></div>
                    <div><div className="text-[10px] text-slate-400">FG%</div><div className="font-bold">{result.input_summary.fg_pct}%</div></div>
                    <div><div className="text-[10px] text-slate-400">3P%</div><div className="font-bold">{result.input_summary.fg3_pct}%</div></div>
                    <div><div className="text-[10px] text-slate-400">FT%</div><div className="font-bold">{result.input_summary.ft_pct}%</div></div>
                  </div>
                  <div className="sm:col-span-1 flex justify-center">
                    <ArrowRight className="w-5 h-5 text-amber-400 rotate-90 sm:rotate-0" />
                  </div>
                  <div className="sm:col-span-5 rounded-xl bg-amber-500/10 border border-amber-500/35 p-3 grid grid-cols-3 gap-2 text-center tabular-nums">
                    <div><div className="text-[10px] text-amber-200/80">NBA PPG</div><div className="font-black text-amber-300">{result.translated_rookie_stats.ppg.toFixed(1)}</div></div>
                    <div><div className="text-[10px] text-amber-200/80">NBA RPG</div><div className="font-black text-amber-300">{result.translated_rookie_stats.rpg.toFixed(1)}</div></div>
                    <div><div className="text-[10px] text-amber-200/80">NBA APG</div><div className="font-black text-amber-300">{result.translated_rookie_stats.apg.toFixed(1)}</div></div>
                    <div><div className="text-[10px] text-amber-200/80">TS%</div><div className="font-black text-white">{result.translated_rookie_stats.ts_pct}%</div></div>
                    <div><div className="text-[10px] text-amber-200/80">3P%</div><div className="font-black text-white">{result.translated_rookie_stats.fg3_pct}%</div></div>
                    <div><div className="text-[10px] text-amber-200/80">Impact</div><div className="font-black text-emerald-300">{result.translated_rookie_stats.impact_score >= 0 ? '+' : ''}{result.translated_rookie_stats.impact_score.toFixed(1)}</div></div>
                  </div>
                </div>
              </div>

              <ProjectionFanChart projection={result.projection} prospect overlayComp={overlayComp}
                showCareer={showCareer} onCareerChange={setShowCareer} />

              {/* Comps & Tiers */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-4 space-y-2.5">
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
                    {t('Projected Career Tier Odds', '巅峰层级概率')}
                  </div>
                  {result.projection.tier_probabilities.map((tp) => (
                    <div key={tp.tier} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span>{t(tp.label_en, tp.label_zh)}</span>
                        <span className="font-mono font-bold" style={{ color: tp.color }}>{tp.probability.toFixed(1)}%</span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                        <div className="h-full rounded-full transition-[width] duration-300 motion-reduce:transition-none" style={{ width: `${tp.probability}%`, backgroundColor: tp.color }} />
                      </div>
                    </div>
                  ))}
                </div>
                <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-4 space-y-2">
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
                    {result.projection.web_approximation ? t('Estimated Historical NBA Comps', '近似历史 NBA 对比') : t('Top Historical NBA Comps', '最相似历史 NBA 轨迹')}
                    <InfoTip term="comps" />
                  </div>
                  {result.projection.comps.slice(0, 5).map((c) => {
                    const active = overlayComp === c;
                    return <div key={`${c.player_id}-${c.comp_season}`}
                      className={`lift-card w-full flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg border text-xs ${active ? 'border-cyan-400 bg-cyan-500/15' : 'border-transparent bg-slate-900/60'}`}>
                    <button type="button" aria-pressed={active}
                      aria-label={t(`Toggle career overlay for ${c.full_name}`, `切换 ${c.full_name} 生涯曲线`)}
                      onClick={() => { setSelectedComp(active ? null : c); if (!active) setShowCareer(true); }}
                      className="flex flex-1 items-center justify-between gap-2 min-w-0 cursor-pointer">
                      <span className="flex items-center gap-2 min-w-0 text-left">
                        <PlayerAvatar playerId={c.player_id} src={c.headshot_url} name={c.full_name} size={28} />
                        <span className="font-semibold text-white">{c.full_name} <span className="text-slate-400 font-normal">({c.comp_season_label})</span></span>
                      </span>
                      <span className="text-cyan-300 font-mono font-bold shrink-0">{c.similarity_pct}%</span>
                    </button>
                    <button type="button" onClick={() => onSelectPlayer(c.player_id)} className="shrink-0 text-slate-400 hover:text-amber-300 underline cursor-pointer">
                      {t('View', '查看')}
                    </button>
                  </div>})}
                </div>
              </div>
            </>
          )}

          {/* Saved comparison tray */}
          {saved.length > 0 && (
            <div className="rounded-2xl border border-slate-800 bg-[#0c1322] p-4 space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  {t('Saved Prospects Tray', '已保存新秀对比栏')}
                </span>
                <button
                  onClick={() => {
                    setSaved([]);
                    localStorage.removeItem('nba_lab_saved_prospects');
                  }}
                  className="text-xs text-slate-500 hover:text-rose-400 flex items-center gap-1 cursor-pointer"
                >
                  <Trash2 className="w-3 h-3" /> {t('Clear', '清空')}
                </button>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {saved.map((sp) => (
                  <div key={sp.id} className="rounded-lg bg-slate-900/70 border border-slate-800 p-2.5 text-xs">
                    <div className="font-bold text-white truncate">{sp.name}</div>
                    <div className="text-[10px] text-slate-400 truncate">{sp.level}</div>
                    <div className="mt-1 font-mono text-amber-300">
                      Yr1 {sp.nbaPpg.toFixed(1)} PPG · Pk {sp.peakImpact >= 0 ? '+' : ''}{sp.peakImpact.toFixed(1)}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
