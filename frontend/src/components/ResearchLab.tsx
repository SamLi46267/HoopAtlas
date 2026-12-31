import { Explanation } from './InfoTip';
import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { useLang } from '../i18n/LanguageContext';
import type { ForecastModel, ResearchReport } from '../types';
import { components, ModelPicker, useForecast, Weights } from './ForecastSettings';
import { SkeletonLoader } from './SkeletonLoader';
import { TableScroll } from './TableScroll';

const metrics = [
  ['impact_score', 'Impact score', '综合影响力'], ['ppg', 'Points', '得分'], ['rpg', 'Rebounds', '篮板'],
  ['apg', 'Assists', '助攻'], ['spg', 'Steals', '抢断'], ['bpg', 'Blocks', '盖帽'],
  ['ts_pct', 'True shooting', '真实命中率'], ['mpg', 'Minutes', '出场时间'], ['survival', 'Survival', '留存率'],
];
const methods: (Exclude<ForecastModel, 'legacy'> | 'persistence')[] = ['adaptive', ...components, 'persistence'];
const percent = (value: number) => (value * 100).toFixed(1) + '%';

export function ResearchLab() {
  const { t } = useLang();
  const { model, labels } = useForecast();
  const [report, setReport] = useState<ResearchReport | null>(null);
  const [failed, setFailed] = useState(false);
  const [year, setYear] = useState(1);
  const [metric, setMetric] = useState('impact_score');
  const [depth, setDepth] = useState(2);
  useEffect(() => {
    let active = true;
    api.getResearch().then((response) => { if (active) setReport(response); })
      .catch(() => { if (active) setFailed(true); });
    return () => { active = false; };
  }, []);
  if (failed) return <p className="text-sm text-amber-300">{t('Research model not installed. Legacy Hybrid remains available.', '尚未安装研究模型，仍可使用经典混合模型。')}</p>;
  if (!report) return <SkeletonLoader label={t('Loading model benchmarks…', '正在加载模型回测…')} />;
  const result = report.horizons[year];
  const survival = metric === 'survival';
  const calibration = result.calibration[metric][depth];
  const weights = Object.fromEntries(components.map((name, index) => [name, calibration.weights[index]]));
  const caption = t('Out-of-time validation', '时间外验证');
  const family: Record<string, string> = {
    shots: t('Shot zones', '投篮分区'), post: t('Post-ups', '背打'), speed: t('Movement', '跑动'),
    advanced: t('Advanced', '进阶'), drives: t('Drives', '突破'), hustle: t('Activity', '拼抢'),
    box: t('Extra box stats', '附加基础数据'), creation: t('Creation', '进攻机会'),
    movement: t('Movement', '跑动'), activity: t('Activity', '拼抢'), full: t('All inputs', '全部特征'),
  };
  return (
    <section className="space-y-4 rounded-2xl border border-amber-400/25 bg-[#0c1322] p-4 sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="section-label">{t('Experimental · 10 horizons', '实验模型 · 10 个预测年限')}</div>
          <h2 className="font-black text-lg text-white">{labels.omnicourt} · {labels.adaptive}</h2>
          <Explanation label={t('Forecast models', '预测模型')} className="block text-sm text-slate-300 leading-relaxed">
          {t('HoopAtlas Omni adds shooting, play types, tracking and activity to the box score. Adaptive Ensemble learns weights from earlier seasons. The legacy model stays the default; methods below are refitted at each cutoff, not external services.',
          'HoopAtlas Omni 在基础统计之外加入投篮、进攻方式、跑动与拼抢。自适应集成使用较早赛季学习权重。默认保留经典模型；下列方法在各截止点重新训练，不调用外部模型。')}
          </Explanation>
        </div>
        <ModelPicker />
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <select className="model-select" aria-label={t('Forecast target', '预测目标')} value={metric}
          onChange={(event) => setMetric(event.target.value)}>
          {metrics.map(([key, english, chinese]) => <option value={key} key={key}>{t(english, chinese)}</option>)}
        </select>
        <select className="model-select" aria-label={t('Years ahead', '预测年限')} value={year}
          onChange={(event) => setYear(Number(event.target.value))}>
          {Object.keys(report.horizons).map((key) => <option value={key} key={key}>{t('Year ' + key, '第 ' + key + ' 年')}</option>)}
        </select>
        <span className="ml-auto text-xs text-slate-400">{caption} · {result.origin} → {report.training_end}</span>
        <Explanation label={t('Error & survival', '误差与留存')} className="block text-xs text-slate-400">{t('Lower errors are better. Statistics are conditional on playing 10+ games. That threshold defines survival. Each horizon uses a different forecast origin but the same final test season.',
        '误差越小越好。统计值以出战至少 10 场为条件，该门槛也用于定义留存。不同年限使用不同预测起点，最终测试赛季相同。')}</Explanation>
      </div>
      <TableScroll label={caption}>
        <table className="w-full min-w-[510px] text-xs tabular-nums text-right">
          <thead className="text-slate-400 bg-slate-900/80">
            <tr>{[t('Method', '模型'), t('Samples', '样本'), survival ? t('Brier score', '布里尔分数') : 'MAE',
              survival ? t('Predicted', '预测') : 'RMSE', survival ? t('Observed', '实际') : t('80% band coverage', '80% 区间覆盖率')]
              .map((title) => <th key={title} className="first:text-left px-3 py-2">{title}</th>)}</tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {methods.map((key) => {
              const score = result.scores[key][metric];
              return <tr key={key} className={model === key ? 'bg-amber-500/10 text-amber-300' : 'text-slate-200'}>
                <th className="text-left px-3 py-2.5">{key === 'adaptive' ? t('Adaptive · base', '自适应 · 原始') : labels[key]}</th>
                <td className="px-3">{score.n}</td><td className="px-3 font-bold">{(survival ? score.brier : score.mae).toFixed(4)}</td>
                <td className="px-3">{survival ? percent(score.predicted) : score.rmse.toFixed(4)}</td>
                <td className="px-3">{key === 'persistence' && !survival ? '—' : percent(survival ? score.observed : score.coverage)}</td>
              </tr>;
            })}
          </tbody>
        </table>
      </TableScroll>
      <div className="rounded-xl p-4 border border-slate-800 bg-slate-950/40 space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-sm font-bold text-white">{t('Base adaptive weights', '原始自适应权重')}</h3>
          <Explanation label={t('Adaptive weights', '自适应权重')} className="block text-xs text-slate-400">{t('Sparse groups borrow pooled weights. Missing peer forecasts redistribute their share. Interview evidence has no numerical weight.', '样本稀少时使用合并权重。缺少相似球员预测时重新分配其权重。采访记录不参与数值评分。')}</Explanation>
          <select className="model-select" value={depth} aria-label={t('Input coverage', '数据覆盖')}
            onChange={(event) => setDepth(Number(event.target.value))}>
            {[t('Box score', '基础数据'), t('Shot zones', '分区数据'), t('Tracking', '追踪数据')].map((label, index) =>
              <option value={index} key={index}>{label}</option>)}
          </select>
          <span className="ml-auto text-xs text-slate-400">{t('Fitted on origins', '拟合起点')} · {result.folds.join(' / ')}</span>
        </div>
        <Weights data={{ ...calibration, weights: weights as Record<typeof components[number], number> }} />
      </div>
      <details className="text-xs text-slate-300">
        <summary className="cursor-pointer font-semibold">{t('Coverage, limitations & feature checks', '数据覆盖、限制与特征检验')}</summary>
        <div className="grid sm:grid-cols-2 gap-2 py-3">
          {Object.entries(report.coverage).map(([key, [start, end, count]]) =>
            <div key={key} className="flex gap-2 justify-between border-b border-slate-800 py-1">
              <span>{family[key]}</span><span>{start - 1}–{end} · {t(count + ' player-seasons', count + ' 个球员赛季')}</span>
            </div>)}
        </div>
        <p className="leading-relaxed">{t('Season-to-date inputs are not training labels. No games before 1990–91. The archive lacks double/triple-double bonuses. Public stat sync does not refresh tracking or retrain models.',
          '本赛季数据不作为训练标签。不含 1990–91 赛季以前的比赛。早期档案缺少两双和三双加分。同步基础数据不会更新追踪数据或重新训练模型。')}</p>
        {Object.keys(result.ablation_mae).length > 0 && <p className="mt-2 leading-relaxed">
          {t('Raw Impact MAE after dropping each group: ', '逐组移除后的原始影响力 MAE：')}
          {Object.entries(result.ablation_mae).map(([key, value]) => family[key] + ' ' + value.toFixed(4)).join(' · ')}
        </p>}
      </details>
    </section>
  );
}
