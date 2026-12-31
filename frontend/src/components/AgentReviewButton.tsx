import { Bot } from 'lucide-react';
import { useLang } from '../i18n/LanguageContext';

export interface ReviewSnapshot {
  source: 'projection' | 'compare' | 'prospect' | 'model';
  title: string;
  evidence: unknown;
}

export type ReviewHandler = (snapshot: ReviewSnapshot) => void;

export function AgentReviewButton({ onClick, disabled }: { onClick: () => void; disabled?: boolean }) {
  const { t } = useLang();
  return <button type="button" disabled={disabled} onClick={onClick}
    className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-cyan-400/30 bg-cyan-400/10 px-3 py-1.5 text-xs font-semibold text-cyan-300 hover:border-cyan-300 transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed">
    <Bot size={15} />{t('Review with AI', 'AI 分析')}
  </button>;
}
