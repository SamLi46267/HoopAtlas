import { useState } from 'react';
import { UserRound } from 'lucide-react';
import { useLang } from '../i18n/LanguageContext';
import photoCatalog from './nbaHeadshots.json';
import archiveCatalog from './archiveHeadshots.json';

interface PlayerAvatarProps {
  playerId?: string;
  src?: string | null;
  name: string;
  size?: number;
  rounded?: 'full' | '2xl';
  className?: string;
}

const PALETTES = [
  'from-amber-500/80 to-orange-600/80 text-slate-950',
  'from-cyan-500/80 to-sky-600/80 text-slate-950',
  'from-emerald-500/80 to-teal-600/80 text-slate-950',
  'from-indigo-500/80 to-purple-600/80 text-white',
  'from-rose-500/80 to-pink-600/80 text-white',
];
const unavailableAvatars = new Set<string>();
const nbaIds: Record<string, number> = photoCatalog.ids;
const preferredPhotos: Record<string, string> = photoCatalog.preferredPhotos;
const localPortraits: Record<string, { path: string; framing?: string }> = photoCatalog.localPortraits;
const espnThumbnails = new Set(photoCatalog.espnThumbnails);
const archiveThumbnails = new Set(photoCatalog.archiveThumbnails);
const knownMissing = new Set(photoCatalog.missingEspn);
const historicalIds: Record<string, string> = photoCatalog.historicalIds;
const commonsFiles: Record<string, string> = photoCatalog.commonsFiles;
const archiveIdentities: Record<string, { ref: string; nba: number | null; source?: string }> = archiveCatalog;

function getInitials(name: string): string {
  const parts = (name || '?').trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0] || ''}${parts[parts.length - 1][0] || ''}`.toUpperCase();
}

function hashName(name: string): number {
  let h = 0;
  for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) | 0;
  return Math.abs(h);
}

export function PlayerAvatar({
  playerId,
  src,
  name,
  size = 40,
  rounded = 'full',
  className = '',
}: PlayerAvatarProps) {
  const { t } = useLang();
  const [failedSources, setFailedSources] = useState<string[]>([]);
  const [loadedSrc, setLoadedSrc] = useState<string | null>(null);
  const rad = rounded === '2xl' ? 'rounded-2xl' : 'rounded-full';
  const palette = PALETTES[hashName(name) % PALETTES.length];
  const archiveIdentity = playerId ? archiveIdentities[playerId] : undefined;
  const source = src?.trim();
  const publicEdition = import.meta.env.MODE === 'pages';
  const primary = source && !(publicEdition && source.startsWith('/')) ? source
    : playerId && !archiveIdentity ? `https://a.espncdn.com/i/headshots/nba/players/full/${playerId}.png` : undefined;
  const nbaId = playerId ? nbaIds[playerId] ?? archiveIdentity?.nba : undefined;
  const nba = nbaId ? `https://cdn.nba.com/headshots/nba/latest/260x190/${nbaId}.png` : undefined;
  const alternative = playerId ? preferredPhotos[playerId] ?? archiveIdentity?.source : undefined;
  const cached = playerId ? localPortraits[playerId] : undefined;
  const thumbnail = import.meta.env.MODE === 'pages' ? undefined : playerId && espnThumbnails.has(playerId) ? `/player-portraits/${playerId}.webp`
    : playerId && archiveThumbnails.has(playerId) ? `/player-portraits/${playerId}.jpg` : cached?.path;
  const archive = playerId && archiveThumbnails.has(playerId) ? `https://a.espncdn.com/i/headshots/nba/players/65/${playerId}.jpg` : undefined;
  const historicalId = playerId ? historicalIds[playerId] ?? archiveIdentity?.ref : undefined;
  const historical = historicalId ? `${photoCatalog.historicalPhotoBase}${historicalId}.jpg` : undefined;
  const commonsFile = playerId ? commonsFiles[playerId] : undefined;
  const commons = commonsFile ? `https://commons.wikimedia.org/wiki/Special:FilePath/${encodeURIComponent(commonsFile)}?width=256` : undefined;
  const sources = archiveIdentity
    ? publicEdition ? [alternative, nba, historical, primary, commons] : [thumbnail, primary, alternative, nba, historical, commons]
    : playerId && knownMissing.has(playerId)
    ? [thumbnail, archive, historical, commons, alternative, nba]
    : [thumbnail, primary, alternative, nba, archive, historical, commons];
  const imageSrc = sources.find(
    (candidate) => candidate && !unavailableAvatars.has(candidate) && !failedSources.includes(candidate)
  );
  const photoTitle = !imageSrc ? t('Player initials · Photo unavailable', '球员姓名首字母 · 暂无照片')
    : imageSrc === archive ? t('Photo source: ESPN archive', '照片来源：ESPN 历史档案')
    : imageSrc === historical ? t('Photo source: Basketball Reference', '照片来源：Basketball Reference')
    : imageSrc === commons ? t(`Wikimedia Commons · ${commonsFile}`, `维基共享资源 · ${commonsFile}`)
    : imageSrc === archiveIdentity?.source ? t('Photo source: historical player archive', '照片来源：历史球员档案')
    : undefined;

  return (
    <div
      style={{ width: size, height: size, fontSize: Math.max(11, Math.round(size * 0.34)) }}
      className={`relative overflow-hidden ${rad} bg-gradient-to-br ${palette} border border-slate-700/80 flex items-center justify-center font-black shrink-0 select-none ${className}`}
      role="img"
      aria-label={name}
      title={photoTitle}
    >
      {!imageSrc && (playerId ? (
        <svg viewBox="0 0 40 40" aria-hidden="true" className="absolute inset-0 h-full w-full">
          <path fill="#0b1324" fillOpacity=".9" fillRule="evenodd" d="M0 0H40V40H0Z M6 5 14 3Q20 12 26 3L34 5Q32 13 38 17V40H2V17Q8 13 6 5Z" />
          <path fill="none" stroke="currentColor" strokeWidth="1.4" opacity=".6" d="M12 3Q20 16 28 3M4 30H36M4 33H36" />
        </svg>
      ) : <UserRound className="absolute w-3/4 h-3/4 opacity-25" aria-hidden="true" />)}
      <span className="relative" aria-hidden="true">{getInitials(name)}</span>
      {imageSrc && (
        <img
          key={imageSrc}
          src={imageSrc}
          alt=""
          width={size}
          height={size}
          loading={size >= 80 ? 'eager' : 'lazy'}
          decoding="async"
          style={imageSrc === cached?.path && cached.framing ? { objectPosition: 'center top', transform: cached.framing } : undefined}
          onLoad={() => setLoadedSrc(imageSrc)}
          onError={() => {
            unavailableAvatars.add(imageSrc);
            setFailedSources((previous) => [...previous, imageSrc]);
          }}
          className={`absolute inset-0 z-10 w-full h-full object-cover object-[50%_24%] bg-slate-900 transition-[opacity,scale] duration-200 ease-[var(--lab-spring)] ${loadedSrc === imageSrc ? 'opacity-100 scale-100' : 'opacity-0 scale-95'}`}
        />
      )}
    </div>
  );
}
