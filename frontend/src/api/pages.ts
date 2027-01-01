import type { liveApi } from './client';
import type { CareerReplay, PlayerRow, PlayerDetailResponse, ProjectionResponse, CustomProspectResponse, QuizDataResponse } from '../types';
import { adjustments, prospects } from './scenarios.json';
import type { CareerSeason } from './careerHistory';

async function read<T>(name: string): Promise<T> {
  if (!/^[\w-]+$/.test(name)) throw new Error('Invalid dataset');
  const response = await fetch(import.meta.env.BASE_URL + 'data/' + name + '.json');
  if (!response.ok) throw new Error('HoopAtlas HTTP ' + response.status);
  return response.json();
}

type Season = PlayerRow & { latest_season: number };
const tiers = ['developing', 'rotation', 'starter', 'standout', 'elite'];
let roster: Season[] | undefined;
let careers: Record<string, CareerSeason[]> | undefined;
const player = (id: string) => read<PlayerDetailResponse>(id);
const forecast = (id: string, model = 'legacy', rookie = false) =>
  read<ProjectionResponse>(id + '-' + model + (rookie ? '-rookie' : ''));

const prospectCache = new Map<string, Promise<unknown>>();
function readProspect<T>(name: string): Promise<T> {
  let pending = prospectCache.get(name);
  if (!pending) {
    pending = read<T>(name).catch(error => {
      prospectCache.delete(name);
      throw error;
    });
    prospectCache.set(name, pending);
  }
  return pending as Promise<T>;
}

export const pagesApi: typeof liveApi = {
  getSummary: () => read('summary'),
  getResearch: () => read('research'),
  getReplayCatalog: () => read('catalog'),
  async getCareerReplay(origin, id) {
    const { cases, horizons, sample } = await read<{
      cases: Record<string, CareerReplay>; horizons: CareerReplay['horizons']; sample: CareerReplay['sample'];
    }>('replay-' + origin);
    return { ...cases[id], horizons, sample };
  },
  async getPlayers({ search, season, pos_group, stable_starters_only, rookies_only,
    sort_by = 'impact_score', order = 'desc', page = 1, limit = 30 }) {
    roster ??= await read<Season[]>('players');
    const query = search?.trim().toLowerCase() || '';
    const matches = roster.filter(row =>
      row.season === (season ?? (rookies_only ? 2027 : row.latest_season)) &&
      (!rookies_only || row.nba_tier.rookie) &&
      (!stable_starters_only || row.is_active_starter || row.is_stable_starter) &&
      (!pos_group || row.pos_group === pos_group) && row.full_name.toLowerCase().includes(query)
    );
    const value = (row: Season) => sort_by === 'rookie_tier'
      ? tiers.indexOf(row.nba_tier.rookie || '') : Number(row[sort_by as keyof Season]);
    const direction = order === 'asc' ? 1 : -1;
    matches.sort((left, right) => direction * (sort_by === 'full_name'
      ? left.full_name.localeCompare(right.full_name) : value(left) - value(right)
      || left.impact_score - right.impact_score) || left.player_id.localeCompare(right.player_id));
    return { total: matches.length, page, limit, items: matches.slice((page - 1) * limit, page * limit) };
  },
  getPlayer: player,
  async getCareer(id) {
    careers ??= await read<Record<string, CareerSeason[]>>('careers');
    return careers[id] ?? [];
  },
  getPlayerProjection: forecast,
  async comparePlayers(ids, model, rookie) {
    const players = await Promise.all(ids.map(async id => {
      const [detail, projection] = await Promise.all([player(id), forecast(id, model, rookie)]);
      const latest_season = detail.seasons.find(row => row.season === projection.current_season)!;
      return { player: detail.player, dna: detail.dna, projection, latest_season, career: detail.seasons as CareerSeason[] };
    }));
    return { players };
  },
  runWhatIf(id, changes, model = 'legacy', rookie = false) {
    const index = adjustments.findIndex(preset =>
      Object.entries(changes).every(([key, value]) => (preset[key as keyof typeof preset] ?? 0) === value));
    if (index < 0) throw new Error('Unknown preset');
    return read(id + '-' + model + (rookie ? '-rookie-' : '-') + index);
  },
  async evaluateProspect(payload, model = 'legacy') {
    const index = prospects.findIndex(preset =>
      Object.entries(preset.data).every(([key, value]) => key === 'name' || payload[key] === value)
      && payload.fga == null && payload.fta == null);
    const templates = await readProspect<CustomProspectResponse[]>('prospects-' + model);
    if (index >= 0) {
      const template = templates[index];
      const name = String(payload.name || template.input_summary.name).trim() || template.input_summary.name;
      return { ...template, input_summary: { ...template.input_summary, name },
        projection: { ...template.projection, player_name: name } };
    }
    const { estimateProspect } = await import('./prospectWeb');
    const [translation, references] = await Promise.all([
      readProspect<import('./prospectWeb').TranslationData>('prospect-translation'),
      readProspect<import('./prospectWeb').ForecastSamples>('prospect-web-' + model),
    ]);
    return estimateProspect(payload, model, translation, references, templates[0]);
  },
  getQuizQuestions: () => read('questions'),
  async evaluateQuiz(answers, era) {
    const { scoreQuiz } = await import('./scoreQuiz');
    return scoreQuiz(await read<QuizDataResponse>('questions'), await read('starters'), answers, era);
  },
  async refreshCurrentSeason() { throw new Error('Read-only'); },
};
