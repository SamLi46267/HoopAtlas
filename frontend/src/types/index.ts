export type Lang = 'en' | 'zh';
export type PlayerPool = 'current' | 'historical' | 'mixed' | 'prime';

type NbaLevel = 'superstar' | 'star' | 'all_star' | 'starter' | 'bench';
export interface NbaTier {
  level: NbaLevel;
  rookie: 'elite' | 'standout' | 'starter' | 'rotation' | 'developing' | null;
  high_upside: boolean;
  limited: boolean;
  peak?: NbaLevel;
  development_weight?: number;
}

export interface PlayerRow {
  nba_tier: NbaTier;
  player_id: string;
  full_name: string;
  position: string;
  pos_group: 'G' | 'W' | 'B';
  headshot_url: string;
  draft_info?: string | null;
  height_in?: number | null;
  weight_lbs?: number | null;
  starter_seasons_hist: number;
  is_stable_starter: boolean;
  is_active_starter: boolean;
  season: number;
  season_label: string;
  team: string;
  age: number;
  experience: number;
  gp: number;
  mpg: number;
  ppg: number;
  rpg: number;
  apg: number;
  spg: number;
  bpg: number;
  tov: number;
  fg_pct: number;
  fg3_pct: number;
  ft_pct: number;
  ts_pct: number;
  rts_pct: number;
  impact_score: number;
  archetype_en?: string | null;
  archetype_zh?: string | null;
}

export interface PlayerDetailResponse {
  player: {
    player_id: string;
    full_name: string;
    position: string;
    pos_group: 'G' | 'W' | 'B';
    debut_year?: number | null;
    birth_year?: number | null;
    height_in?: number | null;
    weight_lbs?: number | null;
    draft_info?: string | null;
    headshot_url: string;
    latest_team: string;
    latest_season: number;
    starter_seasons_hist: number;
    is_stable_starter: boolean;
    is_active_starter: boolean;
    career_minutes: number;
  };
  seasons: Array<Record<string, any>>;
  dna?: {
    scores: Record<string, number>;
    dim_labels: Record<string, { en: string; zh: string }>;
    archetype_en: string;
    archetype_zh: string;
    pos_score: number;
    prime_years: string;
  } | null;
}

export interface MetricBand {
  floor: number;
  median: number;
  ceiling: number;
}

export interface ProjectionPoint {
  season: number;
  season_label: string;
  age: number;
  is_projected: boolean;
  survival_rate: number;
  metrics: Record<string, MetricBand>;
}

export interface HistoricalComp {
  overlap?: number;
  possible?: number;
  player_id: string;
  full_name: string;
  pos_group: string;
  headshot_url: string;
  comp_season: number;
  comp_season_label: string;
  comp_age: number;
  similarity_pct: number;
  base_stats: Record<string, number>;
  trajectory: Array<Record<string, number>>;
}

export interface TierProb {
  tier: string;
  label_en: string;
  label_zh: string;
  color: string;
  probability: number;
}

export interface ProjectionDriver {
  key: string;
  label_en: string;
  label_zh: string;
  delta: number;
  direction: 'pos' | 'neg';
}

export type ComponentModel = 'omnicourt' | 'boosting' | 'ridge' | 'comps' | 'aging';
export type ForecastModel = ComponentModel | 'adaptive' | 'legacy';
export type Depth = 'base' | 'shots' | 'tracking';
export type Profile = {
  season: number;
  collected?: string;
  note?: { date: string; en: string; zh: string; url: string };
} & Partial<Record<'gp' | 'attempts' | 'shot_games' | 'ftr' | 'three_par' | 'post_plays' | 'post_share' | 'post_ppp'
  | 'fade' | 'hook' | 'pullup' | 'stepback' | 'speed_off' | 'speed_def' | 'miles_off36' | 'miles_def36'
  | 'drives36' | 'drive_foul_rate' | 'deflections36' | 'contests36' | 'loose36' | 'usage' | 'pie' | 'pace'
  | 'advanced_games' | 'drive_games' | 'speed_games' | 'hustle_games' | 'ast_pct' | 'reb_pct' | 'def_rating' | 'off_rating'
  | `${'rim' | 'paint' | 'mid' | 'corner' | 'arc'}_${'made' | 'att'}`, number | null>>;
export type Contribution = { n: number; pool_n: number; weights: Record<ComponentModel, number> };
export interface ResearchReport {
  version: string;
  training_end: number;
  coverage: Record<string, [number, number, number]>;
  horizons: Record<number, {
    origin: number;
    folds: number[];
    calibration: Record<string, { n: number; pool_n: number; weights: number[] }[]>;
    scores: Record<string, Record<string, { n: number; mae: number; rmse: number; coverage: number; brier: number; predicted: number; observed: number }>>;
    ablation_mae: Record<string, number>;
  }>;
}

export type ReplayModel = Exclude<ForecastModel, 'legacy'> | 'persistence' | 'tiered';
export type ReplayEntry = {
  player_id: string;
  name: string;
  origin: number;
  season_number: number;
  age: number;
};
export interface ReplayCatalog {
  targets: string[];
  origins: Record<number, number>;
  min_games: number;
  min_minutes: number;
  cases: ReplayEntry[];
}
export interface CareerReplay extends ReplayEntry {
  nba_tier: NbaTier;
  minutes: number;
  baseline: number[];
  sample: number;
  future: {
    season: number;
    actual: (number | null)[];
    tiered: [number, number, number][];
    forecasts: Record<Exclude<ReplayModel, 'persistence' | 'tiered'>, [number, number, number][]>;
  }[];
  horizons: Record<number, {
    scores: ResearchReport['horizons'][number]['scores'];
    calibration_horizon: number;
    calibration_origins: number[];
  }>;
}

export interface ProjectionResponse {
  web_approximation?: boolean;
  rim_protection?: { blocks_per_36: number; shares: number[] };
  nba_tier?: NbaTier;
  forecast_model?: ForecastModel;
  fallback?: boolean;
  depth?: Depth;
  profiles?: Profile[];
  contributions?: Record<string, Contribution>[];
  training_end?: number;
  left_censored?: boolean;
  player_name: string;
  pos_group: string;
  current_age: number;
  current_season: number;
  peak_impact_projected: number;
  history: ProjectionPoint[];
  projection: ProjectionPoint[];
  tier_probabilities: TierProb[];
  projection_drivers?: ProjectionDriver[];
  comps: HistoricalComp[];
  scouting_report: {
    strengths_en: string[];
    strengths_zh: string[];
    swing_skills_en: string[];
    swing_skills_zh: string[];
    summary_en: string;
    summary_zh: string;
  };
  model_blend: {
    ml_weight: number;
    comp_weight: number;
    aging_weight?: number;
    comp_pool_size: number;
  };
}

export interface CustomProspectResponse {
  competition_level: string;
  competition_label_en: string;
  competition_label_zh: string;
  input_summary: Record<string, any>;
  translated_rookie_stats: Record<string, number>;
  projection: ProjectionResponse;
}

export interface PlaybookKeyframe {
  t: number;
  x: number;
  y: number;
}

export interface PlaybookPlayer {
  id: string;
  team: 'off' | 'def';
  label: string;
  isUser: boolean;
  role_en: string;
  role_zh: string;
  keyframes: PlaybookKeyframe[];
}

export interface PlaybookAction {
  type: 'screen' | 'pass' | 'cut' | 'drive' | 'zone';
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  optionKey?: string;
  label_en?: string;
  label_zh?: string;
}

export interface PlaybookOptionBranch {
  kind: 'pass' | 'drive' | 'cut' | 'shot' | 'defense';
  ballTarget: { x: number; y: number };
  playerMoves: Record<string, { x: number; y: number }>;
  callout_en: string;
  callout_zh: string;
}

export interface PlaybookData {
  court: 'half' | 'full';
  durationMs: number;
  scenario_en: string;
  scenario_zh: string;
  players: PlaybookPlayer[];
  ball: Array<{ t: number; x: number; y: number; holder: string }>;
  actions: PlaybookAction[];
  optionBranches?: Record<string, PlaybookOptionBranch>;
}

export interface QuizOption {
  key: string;
  en: string;
  zh: string;
  weights: Record<string, number>;
  pos_bias?: number;
}

export interface QuizQuestion {
  id: number;
  chapter: number;
  type: 'playbook_order' | 'playbook_choice' | 'order' | 'choice' | 'scale';
  title_en: string;
  title_zh: string;
  prompt_en: string;
  prompt_zh: string;
  playbook?: PlaybookData;
  options?: QuizOption[];
  weights?: Record<string, number>;
  reverse?: boolean;
}

export interface QuizChapter {
  id: number;
  en: string;
  zh: string;
  range: [number, number];
}

export interface QuizDataResponse {
  version: string;
  total_questions: number;
  playbook_count: number;
  express_ids?: number[];
  chapters: QuizChapter[];
  questions: QuizQuestion[];
}

export interface CompareEntry {
  player: PlayerDetailResponse['player'] & { draft_pick?: number | null };
  latest_season: Record<string, any>;
  dna?: PlayerDetailResponse['dna'];
  projection: ProjectionResponse;
  career?: import('../api/careerHistory').CareerSeason[];
}

export interface CompareResponse {
  players: CompareEntry[];
}

export interface StarterMatch {
  rank: number;
  player_id: string;
  full_name: string;
  position: string;
  pos_group: string;
  headshot_url: string;
  latest_team: string;
  starter_seasons_hist: number;
  is_stable_starter: boolean;
  is_active_starter: boolean;
  prime_years: string;
  archetype_en: string;
  archetype_zh: string;
  match_pct: number;
  prime_stats: Record<string, number>;
  dna: Record<string, number>;
  shared_traits: Array<{
    dim: string;
    label_en: string;
    label_zh: string;
    user_score: number;
    player_score: number;
  }>;
  key_difference: {
    dim: string;
    label_en: string;
    label_zh: string;
    user_score: number;
    player_score: number;
  };
}

export interface QuizEvaluateResponse {
  answered_count: number;
  total_questions: number;
  era_filter: string;
  pool_size: number;
  user_pos_score: number;
  archetype_en: string;
  archetype_zh: string;
  description_en: string;
  description_zh: string;
  user_dna: Record<string, number>;
  dim_labels: Record<string, { en: string; zh: string }>;
  top_matches: StarterMatch[];
}

export interface SummaryStats {
  total_player_seasons: number;
  total_players: number;
  stable_starters: number;
  active_starters: number;
  season_range: string;
  seasons_min: number;
  seasons_max: number;
  last_sync_utc: string;
  model_metrics: Record<string, any>;
  competition_levels: Array<{ key: string; label_en: string; label_zh: string }>;
}
