import { useLang } from '../i18n/LanguageContext';
import { TERMS } from './InfoTip';

const topics = [
  ['Explorer & tables', '球员库与表格', [
    ['Search and filter the player database, then open any player to see their career projection. Player-seasons count season records; unique players count individuals. Active starters include qualifying rookies.', '搜索及筛选球员库，打开任意球员即可查看生涯预测。球员赛季数统计赛季记录，球员总数按个人统计。现役首发包含符合条件的新秀。'],
    ['Scroll wide tables sideways for more stats. The first column stays pinned. Use Ctrl+K (or Cmd+K) to jump to a player from any tab.', '宽表格可左右滚动查看更多统计，首列保持固定。可在任意页面使用 Ctrl+K（或 Cmd+K）快速跳转至球员。'],
  ]],
  ['NBA tiers & rookie ladder', 'NBA 分级与新秀分级榜', [
    ['Superstar (Impact 6.5+), Star (5.2+), All-Star (4.2+), Starter (1.8+ or 24+ minutes per game) and Bench describe one season, not official honors or starting lineups. The green check marks the separate quiz pool. Peak uses the best median Impact season in the next ten years, not the five-year outcome odds.', '超级巨星（影响力 ≥6.5）、球星（≥5.2）、全明星（≥4.2）、首发（≥1.8 或场均 ≥24 分钟）和替补仅描述单季表现，并非官方荣誉或实际首发阵容。绿色勾号表示另设的测试匹配池。巅峰等级按未来十年影响力中位数最高的赛季计算，与五年巅峰概率不同。'],
    ['Rookie ladder filters the selected season to first NBA appearances. R1 Elite: 600+ minutes and either 4.2 Impact or 19 PPG in 24+ MPG. R2 Standout: 350+ minutes and either 1 Impact or 15 PPG. R3 Starter: 24+ MPG or at least −0.5 Impact in 350+ minutes. R4 Rotation: 14+ MPG. R5 Developing: the rest. Grades describe performance, not draft order. An asterisk marks provisional grades below 350 minutes.', '新秀分级榜仅列出所选赛季首次在 NBA 出场的球员。R1 顶级：累计 ≥600 分钟，且影响力 ≥4.2 或场均 ≥24 分钟得到 ≥19 分。R2 亮眼：累计 ≥350 分钟，且影响力 ≥1 或场均 ≥15 分。R3 首发：场均 ≥24 分钟，或累计 ≥350 分钟且影响力 ≥−0.5。R4 轮换：场均 ≥14 分钟。其余为 R5 培养。等级依据表现而非选秀顺位，星号代表不足 350 分钟的暂定等级。'],
    ['The rising arrow flags high upside through age 23: 600+ minutes, 24+ MPG and either 4.2+ Impact or exceptional scoring (19 PPG through age 20, then 21, 23 or 25 PPG). It does not guarantee a breakout.', '上升箭头表示高潜力：年龄 ≤23 岁、累计 ≥600 分钟、场均 ≥24 分钟，且影响力 ≥4.2 或得分突出（20 岁及以下场均 ≥19 分，21 至 23 岁依次为 21、23、25 分）。这并不保证未来爆发。'],
    ['For NBA Impact and PPG only, Legacy and Adaptive shift toward the player’s current production plus historical age curves. From Bench to Superstar the starting shares are 0/5/20/35/60%, plus 35 points for high upside. Rookie minimums from R5 to R1 are 0/2.5/10/25/55%. The larger signal wins; small samples and older ages reduce the share. These rules are estimates, not learned probabilities. What-If keeps the original grade. Individual models and Custom Prospect stay unchanged.', '仅对 NBA 球员的影响力和得分，经典与自适应模型会参考当前表现及历史年龄曲线。从替补到超级巨星，初始权重为 0/5/20/35/60%，高潜力另加 35 个百分点。R5 至 R1 的新秀起始权重下限为 0/2.5/10/25/55%。两者取高值，小样本和高龄会降低权重。这些是估算规则，并非学习所得的概率。假设模拟保留原始分级，单项模型与自定义新秀评估不变。'],
    ['Career Replay lets you compare tier-adjusted and base Adaptive forecasts at the same cutoff. The benchmark table shows base weights. Adjusted bands blend existing ranges; they are not independently recalibrated.', '在职业生涯重演中可对比同一截止赛季的分级调整版与原始自适应模型。回测表显示原始权重。调整后区间融合已有区间，未经单独重新校准。'],
  ]],
  ['Projections & What-If', '预测与假设模拟', [
    ['Forecasts cover up to ten seasons, with age 45 as the last eligible season. Actual career records remain intact. Archived web model drivers and calibrated tier probabilities retain their original model horizons.', '预测最多覆盖十个赛季，以45岁为最后可预测赛季。实际生涯记录不变。网页版存档归因及经校准的层级概率仍采用原模型的时间跨度。'],
    ['The single-player 10D radar uses box-score style percentiles from the player’s prime seasons, not future or rookie-only predictions. Each dimension is relative to its starter reference pool.', '单球员10维雷达图使用其巅峰赛季的基础统计球风百分位，并非未来预测或仅新秀赛季的数据。每项指标相对于其首发参考群体。'],
    ['The 10-year chart distinguishes actual results, projected median and the 10th–90th percentile range (floor to ceiling). Hover the chart for season, age, range and survival. Survival means playing at least 10 NBA games in that season; projected stats assume that threshold is reached.', '十年图表区分实际结果、预测中位数与第 10 至 90 百分位区间（下限至上限）。悬停图表可查看赛季、年龄、区间与留存率。留存指该赛季至少出战 10 场 NBA 比赛；预测数据以达到该门槛为条件。'],
    ['Legacy Hybrid blends machine learning and historical comparisons; the blend is player-specific. Choose a forecast model in Settings; it applies to Projection, What-If, Compare and Prospect. Historical scenarios are not as-of forecasts; use Career Replay for that.', '经典混合模型融合机器学习与历史相似球员，权重因球员而异。在设置中选择预测模型，将应用于发展预测、假设模拟、对比与新秀评估。历史情景模拟并非当年实时预测；如需历史回测，请使用职业生涯重演。'],
    ['For young rim protectors with at least three elite seasons in the last four, Legacy and Adaptive blend the original BPG estimate with blocks per 36 minutes × projected minutes ÷ 36. The latest season must qualify. The weight declines after age 27. This is a heuristic; the shifted range is not recalibrated.', '对于近四季中至少三季达到精英盖帽水平（含最近一季）的年轻护框手，经典与自适应模型将原始预测与每 36 分钟盖帽数 × 预计上场时间 ÷ 36 加权。27 岁后权重递减。这是经验规则，调整后的区间未经重新校准。'],
    ['What-If Lab: Rim protector adds one block per game to the input, not to the forecast. It does not add steals. The web edition uses presets; local sliders allow custom changes.', '假设实验室：护框提升预设会给输入数据增加场均 1 次盖帽，不增加抢断，也不会直接给预测结果加 1。网页版使用预设，本地版可用滑块自定义。'],
    ['Select a comparable player to overlay their career in cyan. What-If sliders and presets show a live counterfactual curve in emerald, not a guaranteed improvement.', '选择相似球员即可叠加青色生涯曲线。假设模拟滑块与预设以翠绿色曲线展示实时假设结果，并非保证提升。'],
  ]],
  ['Compare & Prospect', '横向对比与新秀评估', [
    ['Rookie seasons compares first-year NBA inputs using today’s model. Open a player for the same rookie scenario and What-If sliders. The DNA radar summarizes the full career. Use Model Lab → Career Replay for forecasts trained only through a historical cutoff.', '勾选新秀赛季后，使用当前模型对比球员 NBA 首年数据。点击球员即可回看新秀赛季并进行假设模拟。球风雷达反映整个生涯。如需仅使用截止赛季数据训练的预测，请前往模型实验室 → 职业生涯重演。'],
    ['Compare overlays up to three players’ ten-year projections, Playstyle DNA radars and career-tier probabilities.', '横向对比最多叠加三位球员的十年预测、球风 DNA 雷达图与生涯层级概率。'],
    ['Prospect translates pre-NBA statistics (high school, NCAA or international competition) to an estimated NBA rookie baseline and forecasts the following ten years.', '新秀评估将进入 NBA 前的高中、NCAA 或国际联赛数据转换为估算的新秀基准，并预测随后十年。'],
    ['Web custom prospects use the local rookie translation formulas and interpolate forecasts from 144 synthetic reference profiles for each model. These browser estimates, historical matches and ranges are approximate and not independently calibrated. The four presets retain their exact exported forecasts; the local app runs full inference.', '网页版自定义新秀使用本地版的新秀换算公式，并依据每种模型的 144 个合成参考样本插值估算。浏览器预测、历史匹配与区间均为近似值，未经独立校准。四个预设保留精确导出结果；本地版执行完整模型推理。'],
  ]],
  ['Playbook quiz & shortcuts', '战术板测试与快捷键', [
    ['No NBA trivia is required. The full quiz has 100 questions, including 24 animated ten-player plays. Choose or rank your priorities to match three stable NBA starters; Express mode has 30 questions.', '无需 NBA 知识。完整测试包含 100 题，其中有 24 套动态十人战术。选择或排列你的场上优先级，匹配三位稳定 NBA 首发；精简模式为 30 题。'],
    ['Choose 1990s to match players using their 1990–91 through 1999–00 seasons. Their style scores use the same calculation, calibrated against starters from that era. All eras includes these profiles and shows each player at most once.', '选择1990年代可依据1990–91至1999–00赛季匹配球员。球风分数使用相同计算方式，并以该年代的首发球员校准。全部年代包含这些档案，每名球员最多出现一次。'],
    ['Use 1–5 to rate, A–D to choose, ← / → to navigate, and Space to play or pause. The question navigator jumps to skipped questions. Focus mode hides the surrounding chrome; Auto-Advance moves on after a choice or rating.', '使用 1–5 评分、A–D 选择、← / → 切换题目、空格播放或暂停。题目导航可跳转至未答题目；专注模式隐藏外围界面，自动前进在单选或评分后切换题目。'],
    ['Click options in priority order or drag ranked cards to reorder them. Up/down controls also rearrange the ranking. Hover or focus an option to preview a branch. Small chevrons indicate player movement direction. Pausing stays in effect until you play again.', '按优先级点击选项，或拖动已排序卡片调整顺序；也可使用上下按钮排序。悬停或聚焦选项可预览分支路线，小箭头指示球员移动方向。暂停状态将保持，直到再次播放。'],
  ]],
  ['Shooting & tracking', '投篮与追踪数据', [
    ['Shot-zone share indicates where the player shoots; FG% indicates accuracy in that region. Select a region or a season to inspect its profile. Season selection only changes the shot profile.', '分区出手占比反映球员的出手位置；命中率反映对应区域的准度。可选择区域或赛季查看其档案，赛季切换仅影响投篮档案。'],
    ['— means unavailable, not zero. Movement and activity describe workload, not willingness or stamina. Verified acceleration and pump-fake counts are unavailable. Interview evidence is qualitative and has no numerical weight.', '— 代表暂无可靠数据，而非零。跑动与活动反映运动负荷，不能衡量意愿或体能。暂无可靠加速度或假投次数。采访记录属于定性信息，不参与数值评分。'],
  ]],
  ['Model Lab & Career Replay', '模型实验室与职业生涯重演', [
    ['HoopAtlas Omni combines box scores with shooting, play types, tracking and activity. Adaptive Ensemble learns weights from earlier seasons. Legacy remains the default. The experimental methods are local, not external forecasting services.', 'HoopAtlas Omni 结合基础统计、投篮、进攻方式、跑动和拼抢。自适应集成使用较早赛季学习权重，经典模型仍为默认。实验方法在本地运行，不调用外部预测服务。'],
    ['Lower MAE, RMSE and Brier scores are better. Bands use the 10th and 90th percentiles of holdout errors; coverage measures how often actual values land inside that range. Sparse calibration groups borrow pooled weights; missing peer forecasts redistribute their share. With fewer than four peers, HoopAtlas Omni fills in for the comps model. Research models share HoopAtlas Omni’s five-year tier estimates.', 'MAE、RMSE 和布里尔分数越低越好。区间取样本外误差的第 10 和 90 百分位；覆盖率衡量实际值落入区间的比例。稀疏校准组借用合并权重；缺失的相似球员预测将重新分配权重。有效相似球员不足四名时由 HoopAtlas Omni 补充。研究模型共用 HoopAtlas Omni 的五年巅峰等级估计。'],
    ['Career Replay forecasts from a player’s first or second season and reveals actual outcomes. All training and calibration use outcomes available by the cutoff; the historical archive was assembled later. Legacy is excluded from replay because its installed weights use later seasons. Rankings use the revealed future only for evaluation, never for original forecast weights.', '职业生涯重演从球员第一或第二年开始预测，并揭晓实际结果。训练与校准只使用截止赛季已知的结果；历史档案为事后整理。经典模型权重含后续赛季，因此不参与重演。揭晓后的排名仅用于评估，不用于原预测权重。'],
    ['Missing actual values in a replay mean fewer than 10 NBA games, not zero production. Survival is evaluated separately each year. The cohort score pools errors across evaluated player-seasons; the no-change baseline uses the cutoff value. Early long-horizon replays borrow earlier shorter-horizon calibration when needed, widening ranges without using future outcomes.', '重演中缺失的实际值表示该赛季 NBA 出战不足 10 场，并非表现为零。每年单独评估留存。同期误差合并各有效球员赛季；保持不变基线以截止赛季数值为准。早期长周期重演必要时借用较短跨度的历史校准并扩大区间，不使用未来结果。'],
    ['The research window starts in 1990–91. Season-to-date inputs are not training labels. The early archive lacks double/triple-double bonuses. Public stat sync does not update tracking or retrain models.', '研究区间始于 1990–91 赛季。本赛季数据不作为训练标签。早期档案缺少两双和三双加分。同步基础数据不会更新追踪数据或重新训练模型。'],
  ]],
] as const;

export function SettingsGuide() {
  const { t } = useLang();
  return (
    <div className="settings-guide space-y-2 mt-4">
      <h2 className="text-lg font-bold text-white">{t('HoopAtlas guide', 'HoopAtlas 使用指南')}</h2>
      <p className="text-sm text-slate-300">{t('Click a circled question mark for help. To show all notes on the page, enable Inline explanations in Settings.', '点击圆圈问号查看说明。在设置中开启页面说明，可直接显示所有注释。')}</p>
      {topics.map(([en, zh, paragraphs]) => (
        <details key={en}>
          <summary>{t(en, zh)}</summary>
          <div className="space-y-3 text-sm text-slate-300 leading-relaxed mt-3">
            {paragraphs.map(([english, chinese]) => <p key={english}>{t(english, chinese)}</p>)}
          </div>
        </details>
      ))}
      <details>
        <summary>{t('Analytics glossary', '数据分析术语')}</summary>
        <div className="space-y-4 mt-3">
          {Object.values(TERMS).map(([en, zh, detailEn, detailZh]) => (
            <div key={en}>
              <h3 className="font-semibold text-sm text-amber-300">{t(en, zh)}</h3>
              <p className="text-sm text-slate-300 leading-relaxed mt-1">{t(detailEn, detailZh)}</p>
            </div>
          ))}
        </div>
      </details>
      <details>
        <summary>{t('Data sources & credits', '数据来源与鸣谢')}</summary>
        <div className="mt-3 text-sm text-slate-300 space-y-2">
          <p>{t('HoopAtlas · ESPN · Draft-Aware Hybrid ML · Branching 100-Q Playbook DNA', 'HoopAtlas · ESPN · 选秀顺位感知模型 · 动态分支 100 题战术 DNA')}</p>
          <p>{t('1990s archive: ', '90 年代档案：')}<a href="https://www.databasebasketball.com/stats_download.htm">databaseBasketball.com</a> · <a href="https://www.persistfolio.com/datasets/nba-careers-eras">Persistfolio</a></p>
          <p>{t('Derived profiles: NBA.com via ', '衍生数据：NBA.com，经由 ')}<a href="https://github.com/sportsdataverse/sportsdataverse-data/blob/main/DATA-USE.md">SportsDataverse</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></p>
        </div>
      </details>
    </div>
  );
}
