import { pagesApi } from './pages';
import type { CareerSeason } from './careerHistory';
import type {
  CompareResponse,
  CareerReplay,
  ReplayCatalog,
  ForecastModel,
  ResearchReport,
  CustomProspectResponse,
  PlayerDetailResponse,
  PlayerPool,
  PlayerRow,
  ProjectionResponse,
  QuizDataResponse,
  QuizEvaluateResponse,
  SummaryStats,
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE || '';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export const liveApi = {
  getSummary: () => request<SummaryStats>('/api/stats/summary'),
  getResearch: () => request<ResearchReport>('/api/models/research'),
  getReplayCatalog: () => request<ReplayCatalog>('/api/models/replays'),
  getCareerReplay: (origin: number, playerId: string) =>
    request<CareerReplay>(`/api/models/replays/${origin}/${encodeURIComponent(playerId)}`),
  getPlayers: (params: {
    search?: string;
    pool?: PlayerPool;
    prime?: boolean;
    season?: number | null;
    pos_group?: string;
    stable_starters_only?: boolean;
    rookies_only?: boolean;
    sort_by?: string;
    order?: 'asc' | 'desc';
    page?: number;
    limit?: number;
  }) => {
    const sp = new URLSearchParams();
    if (params.search) sp.set('search', params.search);
    if (params.pool) sp.set('pool', params.pool);
    if (params.prime) sp.set('prime', 'true');
    if (params.season) sp.set('season', String(params.season));
    if (params.pos_group) sp.set('pos_group', params.pos_group);
    if (params.stable_starters_only) sp.set('stable_starters_only', 'true');
    if (params.rookies_only) sp.set('rookies_only', 'true');
    if (params.sort_by) sp.set('sort_by', params.sort_by);
    if (params.order) sp.set('order', params.order);
    sp.set('page', String(params.page ?? 1));
    sp.set('limit', String(params.limit ?? 30));
    return request<{ total: number; page: number; limit: number; items: PlayerRow[] }>(
      `/api/players?${sp.toString()}`
    );
  },
  getPlayer: (playerId: string) => request<PlayerDetailResponse>(`/api/players/${playerId}`),
  getCareer: (playerId: string) => request<PlayerDetailResponse>(`/api/players/${encodeURIComponent(playerId)}`).then(detail => detail.seasons as CareerSeason[]),
  getPlayerProjection: (playerId: string, model: ForecastModel = 'legacy', rookie = false) =>
    request<ProjectionResponse>(`/api/players/${playerId}/projection?model=${model}&rookie=${rookie}`),
  runWhatIf: (
    playerId: string,
    adjustments: {
      delta_fg3_pct: number;
      delta_ts_pct: number;
      delta_apg: number;
      delta_tov: number;
      delta_stocks: number;
      delta_bpg?: number;
      delta_mpg: number;
    },
    model: ForecastModel = 'legacy',
    rookie = false
  ) =>
    request<ProjectionResponse>(`/api/players/${playerId}/what-if?model=${model}&rookie=${rookie}`, {
      method: 'POST',
      body: JSON.stringify(adjustments),
    }),
  comparePlayers: (playerIds: string[], model: ForecastModel = 'legacy', rookie = false) =>
    request<CompareResponse>(`/api/compare?model=${model}&rookie=${rookie}`, {
      method: 'POST',
      body: JSON.stringify({ player_ids: playerIds }),
    }),
  evaluateProspect: (payload: Record<string, any>, model: ForecastModel = 'legacy') =>
    request<CustomProspectResponse>(`/api/prospect/evaluate?model=${model}`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getQuizQuestions: () => request<QuizDataResponse>('/api/quiz/questions'),
  evaluateQuiz: (answers: Record<string, any>, eraFilter: string) =>
    request<QuizEvaluateResponse>('/api/quiz/evaluate', {
      method: 'POST',
      body: JSON.stringify({ answers, era_filter: eraFilter }),
    }),
  refreshCurrentSeason: () =>
    request<{ status: string; summary: Record<string, number> }>('/api/admin/refresh-current', {
      method: 'POST',
    }),
};

export const api: typeof liveApi = import.meta.env.MODE === 'pages' ? pagesApi : liveApi;
