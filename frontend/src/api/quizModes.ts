import type { QuizDataResponse, QuizQuestion } from '../types';

export type QuizMode = 'full' | 'balanced' | 'express';

const balancedExtra = [7, 8, 9, 21, 24, 32, 37, 51, 54, 57, 62, 63, 68, 72, 80, 81, 82, 83, 87, 94];

export function questionsForMode(data: QuizDataResponse | null, mode: QuizMode): QuizQuestion[] {
  if (!data) return [];
  if (mode === 'full' || !data.express_ids?.length) return data.questions;
  const ids = new Set(data.express_ids);
  if (mode === 'balanced') balancedExtra.forEach((id) => ids.add(id));
  return data.questions.filter((question) => ids.has(question.id));
}

export function answersForQuestions(questions: QuizQuestion[], answers: Record<string, unknown>) {
  return Object.fromEntries(questions.flatMap(({ id }) =>
    answers[id] === undefined ? [] : [[String(id), answers[id]]]));
}
