import { Explanation } from './InfoTip';
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type Dispatch, type SetStateAction } from 'react';
import { Pause, Play, RotateCcw } from 'lucide-react';
import type { PlaybookData } from '../types';
import { useLang } from '../i18n/LanguageContext';
import { interpPos, prepareRoutes, type Lane } from './playbookRoutes';
import { canUseQuizShortcut } from './quizShortcuts';

interface PlaybookCourtProps {
  questionId: number;
  playbook: PlaybookData;
  highlightOption?: string | null;
  shortcutsEnabled?: boolean;
  active: boolean;
  playing: boolean;
  setPlaying: Dispatch<SetStateAction<boolean>>;
}


/**
 * Zero-re-render 60fps SVG Playbook Court:
 * React renders static court geometry once per question/option;
 * requestAnimationFrame mutates SVG transforms directly via refs (~95% less CPU, zero jank).
 */
export function PlaybookCourt({ questionId, playbook, highlightOption = null, shortcutsEnabled = false, active, playing, setPlaying }: PlaybookCourtProps) {
  const { t } = useLang();
  const [speed, setSpeed] = useState<number>(1);
  const [hoveredPlayer, setHoveredPlayer] = useState<string | null>(null);

  const progressRef = useRef<number>(0);
  const playingRef = useRef<boolean>(playing);
  const speedRef = useRef<number>(1);
  const branches = useMemo(() => prepareRoutes(questionId, playbook), [questionId, playbook]);
  const activeBranch = highlightOption ? branches[highlightOption] : undefined;
  const branchRef = useRef(activeBranch);
  const passLines = useRef<Record<string, SVGLineElement | null>>({});
  const positions = useRef<Record<string, { x: number; y: number }>>({});

  const playerGroupsRef = useRef<Record<string, SVGGElement | null>>({});
  const directionRefs = useRef<Record<string, SVGPathElement | null>>({});
  const haloRef = useRef<SVGCircleElement | null>(null);
  const ballRef = useRef<SVGCircleElement | null>(null);
  const shadowRef = useRef<SVGEllipseElement | null>(null);
  const scrubRef = useRef<HTMLInputElement | null>(null);

  playingRef.current = playing;
  speedRef.current = speed;
  branchRef.current = activeBranch;

  const isHalf = playbook.court === 'half';
  const courtW = isHalf ? 50 : 94;
  const courtH = isHalf ? 47 : 50;
  const scale = isHalf ? 10 : 7.4;
  const pad = 16;
  const vbW = courtW * scale + pad * 2;
  const vbH = courtH * scale + pad * 2;
  const sx = (x: number) => pad + x * scale;
  const sy = (y: number) => pad + y * scale;

  const alignPass = (receiver: string) => {
    const line = passLines.current[receiver];
    const point = positions.current[receiver];
    if (!line || !point) return;
    line.setAttribute('x2', sx(point.x).toFixed(1));
    line.setAttribute('y2', sy(point.y).toFixed(1));
  };

  const applyFrame = (p: number) => {
    const preview = branchRef.current;
    const executing = preview && p >= preview.start;
    const baseT = preview ? Math.min(1, p / preview.start) * preview.setup : p;

    for (const pl of playbook.players) {
      const g = playerGroupsRef.current[pl.id];
      if (!g) continue;
      const frames = executing ? preview.tracks[pl.id] : pl.keyframes;
      const time = executing ? p : baseT;
      const point = interpPos(frames, time);
      const { x, y } = point;
      positions.current[pl.id] = point;
      alignPass(pl.id);
      g.setAttribute('transform', `translate(${sx(x).toFixed(1)}, ${sy(y).toFixed(1)})`);
      const direction = directionRefs.current[pl.id];
      if (direction) {
        const next = interpPos(frames, Math.min(1, time + 0.045));
        const dx = next.x - x;
        const dy = next.y - y;
        const moving = Math.abs(dx) + Math.abs(dy) > 0.04;
        direction.setAttribute('visibility', moving ? 'visible' : 'hidden');
        if (moving) direction.setAttribute('transform', `rotate(${Math.atan2(dy, dx) * 180 / Math.PI})`);
      }
    }

    if (haloRef.current) {
      const r = (isHalf ? 15 : 13) + 5 + Math.sin(p * Math.PI * 6) * 2.2;
      haloRef.current.setAttribute('r', r.toFixed(1));
    }

    const { x: bx, y: by } = executing ? interpPos(preview.ball, p) : interpPos(playbook.ball, baseT);
    const flight = executing && preview.flights.find(segment => p >= segment.start && p <= segment.end);
    const flying = !!flight || (executing && preview.lanes.at(-1)?.shot && p > 0.95);
    const lift = flight ? Math.sin(Math.PI * (p - flight.start) / (flight.end - flight.start)) * flight.height : 0;

    if (ballRef.current) {
      ballRef.current.setAttribute('cx', (sx(bx) + (flying ? 0 : isHalf ? 12 : 9)).toFixed(1));
      ballRef.current.setAttribute('cy', (sy(by) - (flying ? lift : isHalf ? 11 : 8)).toFixed(1));
      ballRef.current.setAttribute('r', ((isHalf ? 7.5 : 6.5) + (flying ? lift * 0.08 : 0)).toFixed(1));
    }
    if (shadowRef.current) {
      shadowRef.current.setAttribute('cx', sx(bx).toFixed(1));
      shadowRef.current.setAttribute('cy', (sy(by) + 4).toFixed(1));
      shadowRef.current.setAttribute('fill-opacity', flying ? '0.35' : '0');
    }
    if (scrubRef.current) {
      scrubRef.current.value = p.toFixed(2);
    }
  };

  // Reset on playbook change
  useEffect(() => {
    progressRef.current = 0;
    applyFrame(0);
  }, [playbook]);

  useLayoutEffect(() => {
    if (!playingRef.current) {
      for (const receiver of Object.keys(passLines.current)) alignPass(receiver);
      return;
    }
    if (activeBranch) progressRef.current = Math.max(0, activeBranch.start - 0.04);
    applyFrame(progressRef.current);
  }, [activeBranch, playbook]);

  useEffect(() => {
    const preference = window.matchMedia('(prefers-reduced-motion: reduce)');
    const onChange = (event: MediaQueryListEvent) => { if (event.matches) setPlaying(false); };
    preference.addEventListener('change', onChange);
    return () => preference.removeEventListener('change', onChange);
  }, [setPlaying]);

  useEffect(() => {
    if (!shortcutsEnabled) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== ' ' || !canUseQuizShortcut(event)) return;
      const target = event.target instanceof Element ? event.target : null;
      if (target?.closest('button, a, summary, [role="button"]')) return;
      event.preventDefault();
      setPlaying((prev) => !prev);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [shortcutsEnabled, setPlaying]);

  // Single lightweight rAF loop with zero React re-renders
  useEffect(() => {
    let rafId = 0;
    let lastTs: number | null = null;
    const tick = (ts: number) => {
      if (playingRef.current) {
        if (lastTs !== null) {
          const dt = Math.min(80, ts - lastTs);
          const dur = (playbook.durationMs || 4000) * (branchRef.current ? 1.15 : 1.0);
          progressRef.current = (progressRef.current + (dt * speedRef.current) / dur) % 1;
          applyFrame(progressRef.current);
        }
        lastTs = ts;
      } else {
        lastTs = null;
      }
      rafId = requestAnimationFrame(tick);
    };
    applyFrame(progressRef.current);
    if (!playing || !active) return;
    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [playbook, playing, active]);

  const actions: Lane[] = playbook.actions.filter(action => !action.optionKey || action.type === 'zone');
  if (activeBranch) {
    actions.push(...activeBranch.lanes);
  } else {
    for (const action of playbook.actions) {
      if (!action.optionKey || action.type === 'zone') continue;
      const branch = branches[action.optionKey];
      const lane = branch?.lanes.find(item => item.type === action.type) ?? branch?.lanes[0];
      if (!lane) actions.push(action);
      else if (!actions.includes(lane)) actions.push(lane);
      else if (action.type === 'pass') actions.push(action);
    }
  }
  const rDot = isHalf ? 15 : 13;

  return (
    <div className="rounded-xl border border-slate-700/80 bg-[#0c1424] overflow-hidden shadow-xl">
      {/* Header strip */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2 border-b border-slate-800/80 bg-slate-900/70">
        <div className="flex items-center gap-2 text-xs font-semibold text-amber-300">
          <span className="inline-block w-2 h-2 rounded-full bg-amber-400" />
          <span>{t(playbook.scenario_en, playbook.scenario_zh)}</span>
        </div>
        <div className="flex items-center gap-3 text-[11px] text-slate-400">
          <span className="flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-cyan-500 inline-block" />
            {t('Offense', '进攻')}
          </span>
          <span className="flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block" />
            {t('Defense', '防守')}
          </span>
          <span className="flex items-center gap-1 text-amber-300 font-semibold">
            <span className="w-2.5 h-2.5 rounded-full border-2 border-amber-400 inline-block" />
            {t('YOU', '你')}
          </span>
        </div>
      </div>

      {playbook.optionBranches && (
        <div className="court-callout-slot px-3.5 py-1.5 border-b border-slate-800/80 bg-slate-900/50 text-xs text-slate-400">
          {activeBranch ? (
            <span key={highlightOption} className="court-callout inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-cyan-500/20 border border-cyan-400/40 text-cyan-200 font-semibold">
              <Play className="w-3 h-3" aria-hidden="true" />
              {t(activeBranch.callout_en, activeBranch.callout_zh)}
            </span>
          ) : t('Preview a route', '预览战术路线')}
        </div>
      )}

      {/* Animated SVG Court */}
      <div className="p-2.5 flex justify-center bg-[#080e1a] relative">
        <svg
          viewBox={`0 0 ${vbW} ${vbH}`}
          className="w-full h-auto max-h-[360px] select-none rounded-lg"
          role="img"
          aria-label={t(playbook.scenario_en, playbook.scenario_zh)}
        >
          <defs>
            <linearGradient id="hardwoodV2" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#695039" />
              <stop offset="48%" stopColor="#493626" />
              <stop offset="100%" stopColor="#33261d" />
            </linearGradient>
            <pattern id="hardwoodGrain" width="112" height="30" patternUnits="userSpaceOnUse">
              <rect width="112" height="15" fill="#dfb583" fillOpacity="0.055" />
              <rect y="15" width="112" height="15" fill="#140d09" fillOpacity="0.08" />
              <path d="M0 0H112 M0 15H112 M0 30H112 M32 0V15 M85 15V30" stroke="#17100d" strokeOpacity=".34" fill="none" />
              <path d="M5 5Q40 3 68 6T110 5 M0 11Q34 13 63 10T104 11 M8 20Q38 18 75 21T112 20 M0 26Q27 24 59 27T105 25"
                stroke="#ead2aa" strokeOpacity=".12" strokeWidth=".7" fill="none" />
            </pattern>
            <marker id="arrowPassV2" markerWidth="7" markerHeight="7" refX="10" refY="3.5" orient="auto">
              <path d="M0,0 L7,3.5 L0,7 z" fill="#38bdf8" />
            </marker>
            <marker id="arrowDriveV2" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
              <path d="M0,0 L7,3.5 L0,7 z" fill="#fbbf24" />
            </marker>
            <marker id="arrowCutV2" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
              <path d="M0,0 L7,3.5 L0,7 z" fill="#34d399" />
            </marker>
            <marker id="arrowDefense" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
              <path d="M0,0 L6,3 L0,6 z" fill="#fb7185" />
            </marker>
            <marker id="arrowShot" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
              <path d="M0,0 L6,3 L0,6 z" fill="#f97316" />
            </marker>
          </defs>

          <rect
            x={pad}
            y={pad}
            width={courtW * scale}
            height={courtH * scale}
            fill="url(#hardwoodV2)"
            stroke="#ab8b61"
            strokeWidth={2.5}
            rx={6}
          />
          <rect x={pad} y={pad} width={courtW * scale} height={courtH * scale} rx={6} fill="url(#hardwoodGrain)" pointerEvents="none" />

          {/* Court Markings */}
          {isHalf ? (
            <g stroke="#c9b693" strokeWidth={1.8} fill="none" strokeOpacity={0.82}>
              <rect x={sx(17)} y={sy(0)} width={16 * scale} height={19 * scale} fill="#1e3a5f" fillOpacity={0.28} />
              <circle cx={sx(25)} cy={sy(19)} r={6 * scale} strokeDasharray="6 5" />
              <path d={`M ${sx(19)} ${sy(19)} A ${6 * scale} ${6 * scale} 0 0 0 ${sx(31)} ${sy(19)}`} />
              <path d={`M ${sx(21)} ${sy(5.25)} A ${4 * scale} ${4 * scale} 0 0 0 ${sx(29)} ${sy(5.25)}`} />
              <line x1={sx(22)} y1={sy(4)} x2={sx(28)} y2={sy(4)} stroke="#e2e8f0" strokeWidth={3} />
              <circle cx={sx(25)} cy={sy(5.25)} r={0.9 * scale} stroke="#f59e0b" strokeWidth={2.2} />
              <path
                d={`M ${sx(3)} ${sy(0)} L ${sx(3)} ${sy(14)} A ${23.75 * scale} ${23.75 * scale} 0 0 0 ${sx(47)} ${sy(14)} L ${sx(47)} ${sy(0)}`}
                stroke="#dcc7a2"
              />
              <path d={`M ${sx(19)} ${sy(47)} A ${6 * scale} ${6 * scale} 0 0 1 ${sx(31)} ${sy(47)}`} />
            </g>
          ) : (
            <g stroke="#c9b693" strokeWidth={1.8} fill="none" strokeOpacity={0.82}>
              <line x1={sx(47)} y1={sy(0)} x2={sx(47)} y2={sy(50)} />
              <circle cx={sx(47)} cy={sy(25)} r={6 * scale} />
              <rect x={sx(0)} y={sy(17)} width={19 * scale} height={16 * scale} fill="#1e3a5f" fillOpacity={0.28} />
              <circle cx={sx(19)} cy={sy(25)} r={6 * scale} strokeDasharray="5 4" />
              <line x1={sx(4)} y1={sy(22)} x2={sx(4)} y2={sy(28)} stroke="#e2e8f0" strokeWidth={2.8} />
              <circle cx={sx(5.25)} cy={sy(25)} r={0.9 * scale} stroke="#f59e0b" strokeWidth={2} />
              <path d={`M ${sx(0)} ${sy(3)} L ${sx(14)} ${sy(3)} A ${23.75 * scale} ${23.75 * scale} 0 0 1 ${sx(14)} ${sy(47)} L ${sx(0)} ${sy(47)}`} />
              <rect x={sx(75)} y={sy(17)} width={19 * scale} height={16 * scale} fill="#7f1d1d" fillOpacity={0.22} />
              <circle cx={sx(75)} cy={sy(25)} r={6 * scale} strokeDasharray="5 4" />
              <line x1={sx(90)} y1={sy(22)} x2={sx(90)} y2={sy(28)} stroke="#e2e8f0" strokeWidth={2.8} />
              <circle cx={sx(88.75)} cy={sy(25)} r={0.9 * scale} stroke="#f59e0b" strokeWidth={2} />
              <path d={`M ${sx(94)} ${sy(3)} L ${sx(80)} ${sy(3)} A ${23.75 * scale} ${23.75 * scale} 0 0 0 ${sx(80)} ${sy(47)} L ${sx(94)} ${sy(47)}`} />
            </g>
          )}

          {/* Static Tactical Paths */}
          {playbook.players.map((pl) =>
            pl.keyframes.length >= 2 ? (
              <polyline
                key={`trail-${pl.id}`}
                points={pl.keyframes.map((k) => `${sx(k.x)},${sy(k.y)}`).join(' ')}
                fill="none"
                stroke={pl.team === 'off' ? '#38bdf8' : '#fb7185'}
                strokeOpacity={0.18}
                strokeWidth={1.5}
                strokeDasharray="3 3"
              />
            ) : null
          )}

          {actions.map((act, idx) => {
            const isHighlighted = !highlightOption || !act.optionKey || act.optionKey === highlightOption;
            const isFocused = !!highlightOption && act.optionKey === highlightOption;
            const op = isFocused ? 0.98 : isHighlighted ? 0.42 : 0.1;
            const sw = isFocused ? 3.8 : 2.0;

            if (act.type === 'screen') {
              return (
                <line
                  key={idx}
                  x1={sx(act.x1)}
                  y1={sy(act.y1)}
                  x2={sx(act.x2)}
                  y2={sy(act.y2)}
                  stroke="#fbbf24"
                  strokeWidth={4.5}
                  strokeLinecap="round"
                  opacity={0.85}
                />
              );
            }
            if (act.type === 'zone') {
              return (
                <circle
                  key={idx}
                  cx={sx(act.x1)}
                  cy={sy(act.y1)}
                  r={4.2 * scale}
                  fill="#fb7185"
                  fillOpacity={isFocused ? 0.28 : 0.12}
                  stroke="#fb7185"
                  strokeWidth={1.6}
                  strokeDasharray="4 4"
                  opacity={op}
                />
              );
            }
            const color = act.defense ? '#fb7185' : act.shot ? '#f97316' :
              act.type === 'pass' ? '#38bdf8' : act.type === 'drive' ? '#fbbf24' : '#34d399';
            const marker = act.defense ? 'url(#arrowDefense)' : act.shot ? 'url(#arrowShot)' :
              act.type === 'pass' ? 'url(#arrowPassV2)' : act.type === 'drive' ? 'url(#arrowDriveV2)' : 'url(#arrowCutV2)';
            const receiver = isFocused && act.receiver;
            return (
              <line
                key={`${highlightOption}-${idx}`}
                ref={receiver ? element => { passLines.current[receiver] = element; } : undefined}
                data-receiver={receiver || undefined}
                x1={sx(act.x1)}
                y1={sy(act.y1)}
                x2={sx(act.x2)}
                y2={sy(act.y2)}
                stroke={color}
                strokeWidth={sw}
                strokeDasharray={act.type === 'pass' ? '7 5' : act.type === 'cut' ? '4 4' : undefined}
                markerEnd={marker}
                opacity={op}
              />
            );
          })}


          {/* 10 Animated Players (ref-driven transforms) */}
          {playbook.players.map((pl) => {
            const p0 = pl.keyframes[0] || { x: 25, y: 25 };
            const isOff = pl.team === 'off';
            const fill = isOff ? '#0284c7' : '#e11d48';
            const stroke = pl.isUser ? '#fbbf24' : '#f8fafc';
            const isHov = hoveredPlayer === pl.id;
            const receiving = activeBranch?.lanes.some(lane => lane.receiver === pl.id);

            return (
              <g
                key={pl.id}
                ref={(el) => {
                  playerGroupsRef.current[pl.id] = el;
                }}
                transform={`translate(${sx(p0.x)}, ${sy(p0.y)})`}
                onMouseEnter={() => setHoveredPlayer(pl.id)}
                onMouseLeave={() => setHoveredPlayer(null)}
                className="cursor-pointer"
              >
                <path ref={(element) => { directionRefs.current[pl.id] = element; }}
                  d={`M${rDot + 1} -4.5 L${rDot + 7} 0 L${rDot + 1} 4.5 Z`}
                  fill={isOff ? '#bae6fd' : '#fecdd3'} stroke="#21170f" strokeWidth={1.2} visibility="hidden" />
                {receiving && <circle r={rDot + 4} fill="none" stroke="#67e8f9" strokeWidth={2.5} />}
                {pl.isUser && (
                  <circle
                    ref={haloRef}
                    cx={0}
                    cy={0}
                    r={rDot + 5}
                    fill="none"
                    stroke="#fbbf24"
                    strokeWidth={2.2}
                    strokeOpacity={0.75}
                  />
                )}
                <circle
                  cx={0}
                  cy={0}
                  r={isHov ? rDot + 2 : rDot}
                  fill={fill}
                  stroke={stroke}
                  strokeWidth={pl.isUser ? 3 : 1.8}
                />
                <path d={`M${-rDot + 5} ${-rDot + 6} Q0 ${-rDot + 1} ${rDot - 5} ${-rDot + 6}`}
                  stroke="#ffffff" strokeOpacity="0.45" strokeWidth="1.3" fill="none" strokeLinecap="round" />
                <text x={0} y={4} textAnchor="middle" fill="#ffffff" fontSize={isHalf ? 11 : 10} fontWeight={800}>
                  {pl.label}
                </text>
                {isHov && (pl.role_en || pl.role_zh) && (
                  <g>
                    <rect x={-48} y={-rDot - 24} width={96} height={19} rx={5} fill="#0f172a" stroke="#475569" strokeWidth={1} />
                    <text x={0} y={-rDot - 11} textAnchor="middle" fill="#f8fafc" fontSize={10.5} fontWeight={700}>
                      {t(pl.role_en, pl.role_zh)}
                    </text>
                  </g>
                )}
              </g>
            );
          })}

          {/* Animated Basketball */}
          <ellipse ref={shadowRef} cx={0} cy={0} rx={6} ry={3} fill="#000" fillOpacity={0} />
          <circle ref={ballRef} cx={0} cy={0} r={isHalf ? 7.5 : 6.5} fill="#f97316" stroke="#1e293b" strokeWidth={1.5} />
        </svg>
      </div>

      {/* Real-time playback controls */}
      <div className="flex flex-wrap items-center gap-3 px-3.5 py-2 border-t border-slate-800/80 bg-slate-900/60">
        <button
          onClick={() => setPlaying((p) => !p)}
          className="flex items-center gap-1 px-2.5 py-1 rounded-md bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 text-xs font-semibold cursor-pointer"
        >
          {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
          <span>{playing ? t('Pause', '暂停') : t('Play', '播放')}</span>
        </button>
        <button
          onClick={() => {
            progressRef.current = 0;
            applyFrame(0);
          }}
          className="flex items-center gap-1 px-2 py-1 rounded-md bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs cursor-pointer"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>{t('Replay', '重播')}</span>
        </button>
        <Explanation label={t('Player movement', '球员移动')} className="block px-3.5 pb-2 text-[11px] text-slate-400 bg-[#080e1a]">
        {t('Small chevrons show players’ movement direction.', '小箭头表示球员的移动方向。')}
        </Explanation>

        <input
          ref={scrubRef}
          aria-label={t('Playbook timeline', '战术播放进度')}
          type="range"
          min={0}
          max={1}
          step={0.01}
          defaultValue={0}
          onChange={(e) => {
            setPlaying(false);
            const v = parseFloat(e.target.value);
            progressRef.current = v;
            applyFrame(v);
          }}
          className="flex-1 min-w-[120px] accent-amber-400 cursor-pointer"
        />

        <div className="flex items-center gap-1">
          {[0.5, 1, 1.5].map((s) => (
            <button
              key={s}
              onClick={() => setSpeed(s)}
              aria-pressed={speed === s}
              aria-label={t(`Playback speed ${s}x`, `播放速度 ${s} 倍`)}
              className={`px-2 py-0.5 rounded text-[11px] font-mono cursor-pointer ${
                speed === s
                  ? 'bg-cyan-500/25 text-cyan-300 border border-cyan-500/40'
                  : 'text-slate-400 hover:text-slate-200 border border-transparent'
              }`}
            >
              {s}x
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
