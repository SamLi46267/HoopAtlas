import type { QuizDataResponse, QuizEvaluateResponse, QuizOption, StarterMatch } from '../types';

type Starter = Pick<StarterMatch, 'player_id' | 'full_name' | 'position' | 'pos_group' | 'headshot_url'
  | 'latest_team' | 'starter_seasons_hist' | 'is_stable_starter' | 'is_active_starter' | 'prime_years'
  | 'archetype_en' | 'archetype_zh'> & Record<string, number> & { quiz_era?: '1990s' };
type Starters = { pool: Starter[]; labels: QuizEvaluateResponse['dim_labels'] };
const sum = (values: number[]) => values.reduce((total, value) => total + value, 0);
const mean = (values: number[]) => sum(values) / values.length;
const clamp = (value: number, bound: number) => Math.min(bound, Math.max(-bound, value));
const round = (value: number) => Number(value.toFixed(1));

function archetype(scores: number[]) {
  const [sg, tp, rp, pm, ef, ob, pd, rim, reb, pace] = scores;
  if (rim >= 72 && reb >= 68 && tp >= 58) return [
    "Stretch Rim-Protecting Big",
    "空间型护框内线",
    "You anchor the paint defensively while spacing defenses out to the perimeter on offense.",
    "你在防守端镇守禁区、送出护框威慑，进攻端又能拉到外线为队友拉开空间。",
  ];
  if (rim >= 72 && pm >= 60 && reb >= 66) return [
    "Playmaking Interior Hub",
    "策应型全能内线中枢",
    "You defend the glass and rim while dissecting coverages from the elbow, post, and short-roll.",
    "你在内线保护篮板并护框，同时能在肘区、低位与短顺下像控卫一样策应全队。",
  ];
  if (rim >= 72 && reb >= 68) return [
    "Paint Anchor & Rim Protector",
    "禁区守护神 / 护框中锋",
    "You dominate the paint through verticality, glass control, screens, and high-efficiency finishing.",
    "你靠垂直起跳护框、强势篮板卡位、高质量掩护和高效率终结统治禁区。",
  ];
  if (ob >= 72 && pm >= 72 && sg >= 68) return [
    "Heliocentric Offensive Engine",
    "持球大核 / 进攻发起引擎",
    "You bend entire defenses with your handle, pull-up threat, and rapid pick-and-roll reads.",
    "你凭借持球威胁、挡拆阅读和全能出球能力，一人撑起球队的进攻引擎。",
  ];
  if (pm >= 74 && pd >= 60 && sg < 68) return [
    "Two-Way Floor General",
    "攻防兼备指挥官后卫",
    "You orchestrate the game with low-mistake reads while applying intense perimeter defense.",
    "你用精准的组织串联掌控节奏，同时在外线防守端给予对手窒息压迫。",
  ];
  if (pm >= 74) return [
    "Pass-First Floor General",
    "组织型球场大脑",
    "You stay two passes ahead of the defense, creating easy shots for everyone around you.",
    "你总是领先防守两步看清传球路线，源源不断地为队友制造轻松得分机会。",
  ];
  if (tp >= 74 && ob >= 66 && sg >= 68) return [
    "Pull-Up Sharpshooting Creator",
    "持投三分射手 / 进攻核心",
    "Your deep range and off-the-dribble shot-making stretch defenses past their breaking point.",
    "你超远的射程和自主持球投射能力，能够强行拉爆对手的防线空间。",
  ];
  if (tp >= 72 && pd >= 62 && ob < 66) return [
    "3-and-D Perimeter Wing",
    "3D 顶级侧翼防守射手",
    "Every winning team needs you: lockdown point-of-attack defense paired with reliable spacing.",
    "每支争冠球队都渴望的拼图：顶级外线单防锁死核心，搭配冷血稳定的无球三分。",
  ];
  if (tp >= 74 && ob < 62) return [
    "Movement Catch-and-Shoot Specialist",
    "无球跑位空间射手",
    "You warp the court without dominating the ball, punishing every screen and closeout.",
    "无需大量球权，你靠不知疲倦的无球跑位、绕掩护接球投篮撕裂防线。",
  ];
  if ((pd >= 62 || rim >= 62) && rp >= 62 && sg >= 62) return [
    "Two-Way Slashing Playmaker",
    "攻防一体冲击型侧翼",
    "You pressure the rim downhill, playmake off advantage creation, and defend multiple spots.",
    "你能持球强突篮下制造杀伤、在包夹中分球，同时在防守端换防多个位置。",
  ];
  if (sg >= 72 && rp >= 66) return [
    "Three-Level Slasher & Scorer",
    "三威胁突破得分手",
    "You hunt buckets at all three levels and thrive attacking defenders straight to the rim.",
    "你精通三层进攻，擅长用犀利的第一步和对抗持续冲击篮筐终结得分。",
  ];
  if (pace >= 70 && pm >= 58 && reb >= 58) return [
    "All-Around Versatile Connector",
    "全能型转换枢纽",
    "You impact every box-score column through pace, smart cuts, rebounding, and sharp decisions.",
    "你凭借转换速度、聪明空切、篮板拼抢和稳健决策，在数据栏每一项都留下贡献。",
  ];
  if (pd >= 70 && ef >= 56) return [
    "Perimeter Stopper & Energy Wing",
    "外线大锁 / 能量型拼图",
    "You bring relentless motor, disruptive hands, and winning hustle plays on every trip.",
    "你每回合都倾注十足能量，用积极的缠绕防守和脏活累活改变比赛走势。",
  ];
  return [
    "Balanced Two-Way Starter",
    "均衡型团队首发球员",
    "You adapt seamlessly to whatever your squad needs — smart, scalable, and steady on both ends.",
    "你能根据球队需要随时切换角色，在攻防两端都保持冷静、稳健且高适配度。",
  ];
}

export function scoreQuiz(data: QuizDataResponse, { pool, labels }: Starters,
  answers: Record<string, unknown>, era: string): QuizEvaluateResponse {
  const dims = Object.keys(labels);
  const raw = dims.map(() => 0);
  const scale = dims.map(() => 0);
  let bias = 0;
  let weight = 0;
  let answered = 0;

  function add(option: Pick<QuizOption, 'weights' | 'pos_bias'>, factor: number, range: number) {
    dims.forEach((dim, index) => {
      const amount = option.weights?.[dim] ?? 0;
      raw[index] += factor * amount;
      scale[index] += range * Math.abs(amount);
    });
    if (option.pos_bias != null) {
      bias += factor * option.pos_bias;
      weight += range === 1 ? Math.abs(option.pos_bias) : Math.abs(factor);
    }
  }

  for (const question of data.questions) {
    const answer = answers[question.id];
    if (answer == null) continue;
    const options = question.options || [];
    if (question.type === 'scale') {
      if (typeof answer !== 'number' || answer < 1 || answer > 5) continue;
      add({ ...question, weights: question.weights || {} }, (answer - 3) / (question.reverse ? -2 : 2), 1);
    } else if (question.type.endsWith('order')) {
      if (!Array.isArray(answer) || answer.length < 2) continue;
      options.forEach(option => add(option, [1, 0.45, -0.25, -0.85][answer.indexOf(option.key)] ?? 0, 0.55));
    } else {
      if (!options.some(option => option.key === answer)) continue;
      options.forEach(option => add(option, option.key === answer ? 1.35 : 0, 0.45 * 1.35));
    }
    answered++;
  }

  const ratios = raw.map((value, index) => clamp(value / Math.max(3, scale[index] * 0.44), 2.2));
  const center = mean(ratios);
  const spread = Math.max(0.35, Math.sqrt(mean(ratios.map(value => (value - center) ** 2))));
  const user = ratios.map(value =>
    51 + 44 * Math.tanh(0.95 * (0.65 * value + 0.35 * clamp((value - center) / spread, 1.9))));
  const position = 50 + clamp(48 * Math.tanh(1.65 * (weight > 0.5 ? bias / weight : 0)), 46);
  const emphasis = user.map(value => 1 + 0.55 * Math.min(1, Math.abs(value - 50) / 45));
  const centered = (values: number[]) => {
    const average = mean(values);
    return values.map((value, index) => (value - average) * emphasis[index]);
  };
  const style = centered(user);
  const candidates = pool.filter(row => {
    if (era === 'active') return row.is_active_starter;
    if (!row.is_stable_starter) return false;
    if (row.quiz_era === '1990s') return era === 'all' || era === '1990s';
    if (era === '1990s') return false;
    const year = Number(row.prime_years?.slice(0, 4)) + 1 || row.latest_season;
    return era === 'all' || (era === '2000s' && year >= 2000 && year < 2010)
      || (era === '2010s' && year >= 2010 && year < 2020) || (era === '2020s' && year >= 2020);
  });
  const ranked = candidates.map(row => {
    const values = dims.map(dim => row[dim]);
    const other = centered(values);
    const cosine = sum(style.map((value, index) => value * other[index])) /
      ((Math.hypot(...style) || 1) * (Math.hypot(...other) || 1));
    const distance = Math.sqrt(sum(values.map((value, index) =>
      (user[index] - value) ** 2 * emphasis[index])) / sum(emphasis));
    const fit = Math.max(0, 1 - Math.abs(position - (row.pos_score || 50)) / 90);
    const score = 0.29 * (cosine + 1) + 0.30 * Math.max(0, 1 - distance / 52) + 0.12 * fit;
    return { row, score };
  }).sort((left, right) => right.score - left.score);

  const seen = new Set<string>();
  const matches = ranked.filter(({ row }) => {
    if (seen.has(row.player_id)) return false;
    seen.add(row.player_id);
    return true;
  }).slice(0, 3).map(({ row, score }, index) => {
    const traits = dims.map((dim, offset) => {
      const difference = Math.abs(user[offset] - row[dim]);
      return { difference, proximity: difference - 0.075 * (user[offset] + row[dim]),
        trait: { dim, label_en: labels[dim].en, label_zh: labels[dim].zh,
          user_score: round(user[offset]), player_score: round(row[dim]) } };
    });
    const biggest = traits.reduce((best, next) => next.difference > best.difference ? next : best);
    return {
      ...row, rank: index + 1, match_pct: round(54 + score * 44.5),
      is_stable_starter: !!row.is_stable_starter, is_active_starter: !!row.is_active_starter,
      dna: Object.fromEntries(dims.map(dim => [dim, round(row[dim])])),
      prime_stats: { ppg: row.prime_ppg, apg: row.prime_apg, rpg: row.prime_rpg, spg: row.prime_spg,
        bpg: row.prime_bpg, ts_pct: row.prime_ts },
      shared_traits: traits.sort((left, right) => left.proximity - right.proximity).slice(0, 3).map(item => item.trait),
      key_difference: biggest.trait,
    };
  });
  const [archetype_en, archetype_zh, description_en, description_zh] = archetype(user.map(round));
  return {
    answered_count: answered, total_questions: data.questions.length, era_filter: era,
    pool_size: seen.size, user_pos_score: round(position), dim_labels: labels,
    user_dna: Object.fromEntries(dims.map((dim, index) => [dim, round(user[index])])),
    archetype_en, archetype_zh, description_en, description_zh, top_matches: matches,
  };
}
