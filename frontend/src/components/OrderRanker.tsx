import { Explanation } from './InfoTip';
import { useState } from 'react';
import { ArrowDown, ArrowUp, GripVertical, RotateCcw } from 'lucide-react';
import type { QuizOption } from '../types';
import { useLang } from '../i18n/LanguageContext';

interface OrderRankerProps {
  options: QuizOption[];
  value: string[];
  onChange: (nextOrder: string[]) => void;
  onHoverOption?: (key: string | null) => void;
}

const RANK_BADGE = [
  'bg-amber-500 text-slate-950',
  'bg-cyan-400 text-slate-950',
  'bg-indigo-400 text-slate-950',
  'bg-slate-600 text-slate-100',
];

export function OrderRanker({ options, value, onChange, onHoverOption }: OrderRankerProps) {
  const { t } = useLang();
  const [dragIdx, setDragIdx] = useState<number | null>(null);

  const handleTogglePick = (key: string) => {
    if (value.includes(key)) {
      onChange(value.filter((k) => k !== key));
    } else {
      onChange([...value, key]);
    }
  };

  const move = (idx: number, dir: -1 | 1) => {
    const target = idx + dir;
    if (target < 0 || target >= value.length) return;
    const copy = [...value];
    [copy[idx], copy[target]] = [copy[target], copy[idx]];
    onChange(copy);
  };

  const handleDrop = (targetIdx: number) => {
    if (dragIdx === null || dragIdx === targetIdx) {
      setDragIdx(null);
      return;
    }
    const copy = [...value];
    const [moved] = copy.splice(dragIdx, 1);
    copy.splice(targetIdx, 0, moved);
    onChange(copy);
    setDragIdx(null);
  };

  const optMap = Object.fromEntries(options.map((o) => [o.key, o]));
  const unpicked = options.filter((o) => !value.includes(o.key));

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between text-xs text-slate-400">
        <Explanation label={t('Ranking options', '选项排序')}>
          {t(
            'Click options in order (#1 → #4) or drag ranked cards to reorder. Hover to preview a branch while the court is playing.',
            '按顺序点击选项（第1 → 第4）或直接拖拽调整顺序。战术板播放时，悬停选项可预览路线。'
          )}
        </Explanation>
        {value.length > 0 && (
          <button
            onClick={() => onChange([])}
            className="flex items-center gap-1 text-slate-400 hover:text-amber-300 cursor-pointer shrink-0 ml-auto"
          >
            <RotateCcw className="w-3 h-3" />
            <span>{t('Reset', '重置')}</span>
          </button>
        )}
      </div>

      {/* Ranked slots (Drag & Drop enabled) */}
      {value.length > 0 && (
        <div className="space-y-2">
          {value.map((key, idx) => {
            const opt = optMap[key];
            if (!opt) return null;
            return (
              <div
                key={key}
                draggable
                onDragStart={() => setDragIdx(idx)}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => handleDrop(idx)}
                onDragEnd={() => setDragIdx(null)}
                onMouseEnter={() => onHoverOption?.(key)}
                onMouseLeave={() => onHoverOption?.(null)}
                onFocus={() => onHoverOption?.(key)}
                onBlur={(event) => { if (!event.currentTarget.contains(event.relatedTarget)) onHoverOption?.(null); }}
                className={`flex items-center gap-2.5 p-3 rounded-xl border transition-all cursor-grab active:cursor-grabbing ${
                  dragIdx === idx
                    ? 'border-cyan-400 bg-cyan-500/15 opacity-75'
                    : 'border-amber-500/40 bg-amber-500/10'
                }`}
              >
                <GripVertical className="w-4 h-4 text-slate-500 shrink-0" />
                <span
                  className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs font-black shrink-0 ${
                    RANK_BADGE[idx] || RANK_BADGE[3]
                  }`}
                >
                  #{idx + 1}
                </span>
                <div className="flex-1 text-sm text-slate-100 leading-snug">
                  <span className="font-mono text-xs text-amber-300 mr-1.5">{opt.key}.</span>
                  {t(opt.en, opt.zh)}
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    onClick={() => move(idx, -1)}
                    disabled={idx === 0}
                    className="p-2 rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-30 cursor-pointer"
                    aria-label={t(`Move ${key} up`, `上移 ${key}`)}
                  >
                    <ArrowUp className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => move(idx, 1)}
                    disabled={idx === value.length - 1}
                    className="p-2 rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-30 cursor-pointer"
                    aria-label={t(`Move ${key} down`, `下移 ${key}`)}
                  >
                    <ArrowDown className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => handleTogglePick(key)}
                    aria-label={t(`Remove ${key} from ranking`, `将 ${key} 移出排序`)}
                    className="px-2.5 py-2 rounded text-[11px] bg-slate-800 hover:bg-rose-500/30 text-slate-300 cursor-pointer"
                  >
                    ✕
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Unpicked pool */}
      {unpicked.length > 0 && (
        <div className="grid grid-cols-1 gap-2">
          {unpicked.map((opt) => (
            <button
              key={opt.key}
              onClick={() => handleTogglePick(opt.key)}
              onMouseEnter={() => onHoverOption?.(opt.key)}
              onMouseLeave={() => onHoverOption?.(null)}
              onFocus={() => onHoverOption?.(opt.key)}
              onBlur={() => onHoverOption?.(null)}
              className="w-full text-left flex items-center gap-3 p-3 rounded-xl border border-slate-700/80 bg-slate-900/60 hover:bg-slate-800/80 hover:border-cyan-500/50 transition-all cursor-pointer"
            >
              <span className="w-7 h-7 rounded-lg bg-slate-800 border border-slate-600 text-slate-300 flex items-center justify-center text-xs font-bold shrink-0">
                {opt.key}
              </span>
              <span className="text-sm text-slate-200 leading-snug">{t(opt.en, opt.zh)}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
