import { useEffect, useRef, useState } from 'react';
import { Search, X } from 'lucide-react';
import { api } from '../api/client';
import type { PlayerRow } from '../types';
import { useLang } from '../i18n/LanguageContext';
import { PlayerAvatar } from './PlayerAvatar';

interface QuickSearchModalProps {
  open: boolean;
  onClose: () => void;
  onSelectPlayer: (playerId: string) => void;
}

export function QuickSearchModal({ open, onClose, onSelectPlayer }: QuickSearchModalProps) {
  const { t } = useLang();
  const [query, setQuery] = useState('');
  const [items, setItems] = useState<PlayerRow[]>([]);
  const [activeIdx, setActiveIdx] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const dialogRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (open) {
      const previous = document.activeElement as HTMLElement | null;
      inputRef.current?.focus();
      return () => {
        if (previous?.isConnected) previous.focus({ preventScroll: true });
      };
    } else {
      setQuery('');
      setActiveIdx(0);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const timer = setTimeout(() => {
      api
        .getPlayers({ search: query, sort_by: 'impact_score', order: 'desc', limit: 8 })
        .then((res) => {
          setItems(res.items);
          setActiveIdx(0);
        })
        .catch(() => {});
    }, 120);
    return () => clearTimeout(timer);
  }, [query, open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
      else if (e.key === 'Tab') {
        const focusable = dialogRef.current?.querySelectorAll<HTMLElement>('button, input');
        if (!focusable?.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
      else if (e.key === 'ArrowDown') {
        e.preventDefault();
        setActiveIdx((i) => Math.max(0, Math.min(items.length - 1, i + 1)));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setActiveIdx((i) => Math.max(0, i - 1));
      } else if (e.key === 'Enter' && items[activeIdx]) {
        e.preventDefault();
        onSelectPlayer(items[activeIdx].player_id);
        onClose();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, items, activeIdx, onClose, onSelectPlayer]);

  if (!open) return null;

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 z-50 bg-slate-950/75 backdrop-blur-sm flex items-start justify-center pt-20 px-4"
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-label={t('Quick player search', '快速球员搜索')}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-lg rounded-2xl border border-slate-700 bg-[#0d1526] shadow-2xl overflow-hidden"
      >
        <div className="flex items-center gap-3 px-4 py-3 border-b border-slate-800">
          <Search className="w-4 h-4 text-amber-400 shrink-0" />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t('Jump to any NBA player (1990–2027)...', '快速搜索跳转任意 NBA 球员 (1990–2027)...')}
            aria-label={t('Search NBA players', '搜索 NBA 球员')}
            className="flex-1 bg-transparent text-sm text-white placeholder:text-slate-500 focus:outline-none"
          />
          <button onClick={onClose} aria-label={t('Close search', '关闭搜索')} className="p-1 text-slate-400 hover:text-white cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-[340px] overflow-y-auto divide-y divide-slate-800/60">
          {items.map((p, idx) => (
            <button
              key={`${p.player_id}-${p.season}`}
              onClick={() => {
                onSelectPlayer(p.player_id);
                onClose();
              }}
              onMouseEnter={() => setActiveIdx(idx)}
              className={`w-full flex items-center justify-between px-4 py-2.5 text-left transition-colors cursor-pointer ${
                idx === activeIdx ? 'bg-amber-500/15' : 'hover:bg-slate-800/50'
              }`}
            >
              <div className="flex items-center gap-3 min-w-0">
                <PlayerAvatar playerId={p.player_id} src={p.headshot_url} name={p.full_name} size={34} />
                <div className="min-w-0">
                  <div className="text-sm font-bold text-white truncate">{p.full_name}</div>
                  <div className="text-[11px] text-slate-400 truncate">
                    {p.team || 'NBA'} · {p.position} · {p.season_label}
                  </div>
                </div>
              </div>
              <div className="text-right tabular-nums shrink-0 ml-3">
                <div className="text-xs font-bold text-white">{p.ppg.toFixed(1)} PPG</div>
                <div className="text-[11px] text-amber-400 font-mono">
                  {p.impact_score >= 0 ? '+' : ''}{p.impact_score.toFixed(1)} Imp
                </div>
              </div>
            </button>
          ))}
        </div>

        <div className="px-4 py-2 border-t border-slate-800 text-[11px] text-slate-500 flex justify-between">
          <span>↑↓ {t('navigate', '选择')} · Enter {t('open', '打开')}</span>
          <span>ESC {t('close', '关闭')}</span>
        </div>
      </div>
    </div>
  );
}
