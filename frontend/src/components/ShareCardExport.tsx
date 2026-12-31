import { Download } from 'lucide-react';
import type { QuizEvaluateResponse } from '../types';
import { useLang } from '../i18n/LanguageContext';

interface ShareCardExportProps {
  result: QuizEvaluateResponse;
}

export function ShareCardExport({ result }: ShareCardExportProps) {
  const { lang, t } = useLang();

  const handleDownload = () => {
    const W = 1200;
    const H = 675;
    const canvas = document.createElement('canvas');
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Dark war-room gradient background
    const grad = ctx.createLinearGradient(0, 0, W, H);
    grad.addColorStop(0, '#070b14');
    grad.addColorStop(0.55, '#0f172a');
    grad.addColorStop(1, '#111c33');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);

    // Subtle border frame
    ctx.strokeStyle = 'rgba(245, 158, 11, 0.45)';
    ctx.lineWidth = 3;
    ctx.strokeRect(20, 20, W - 40, H - 40);

    // Header
    ctx.fillStyle = '#f59e0b';
    ctx.font = 'bold 18px Inter, system-ui, sans-serif';
    ctx.fillText(t('HOOPATLAS  ·  100-QUESTION PLAYBOOK DNA REPORT', 'HOOPATLAS  ·  100 题战术 DNA 报告'), 54, 68);

    ctx.fillStyle = '#ffffff';
    ctx.font = '900 42px Inter, system-ui, sans-serif';
    const archTitle = lang === 'zh' ? result.archetype_zh : result.archetype_en;
    ctx.fillText(archTitle, 54, 124);

    ctx.fillStyle = '#94a3b8';
    ctx.font = '500 18px Inter, system-ui, sans-serif';
    const desc = lang === 'zh' ? result.description_zh : result.description_en;
    ctx.fillText(desc.slice(0, 74), 54, 160);

    // Left: 10-Axis Radar Chart
    const cx = 305;
    const cy = 415;
    const R = 165;
    const dims = Object.keys(result.user_dna);
    const N = dims.length;

    // Radar concentric rings
    for (let ring = 1; ring <= 4; ring++) {
      const rr = (R * ring) / 4;
      ctx.beginPath();
      for (let i = 0; i < N; i++) {
        const ang = -Math.PI / 2 + (i * 2 * Math.PI) / N;
        const x = cx + Math.cos(ang) * rr;
        const y = cy + Math.sin(ang) * rr;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.closePath();
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.2)';
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }

    // Axes & labels
    ctx.font = '600 13px Inter, system-ui, sans-serif';
    dims.forEach((d, i) => {
      const ang = -Math.PI / 2 + (i * 2 * Math.PI) / N;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + Math.cos(ang) * R, cy + Math.sin(ang) * R);
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.18)';
      ctx.stroke();

      const lx = cx + Math.cos(ang) * (R + 28);
      const ly = cy + Math.sin(ang) * (R + 22);
      ctx.fillStyle = '#cbd5e1';
      ctx.textAlign = Math.cos(ang) > 0.2 ? 'left' : Math.cos(ang) < -0.2 ? 'right' : 'center';
      const lbl = lang === 'zh' ? result.dim_labels[d]?.zh || d : result.dim_labels[d]?.en || d;
      ctx.fillText(lbl, lx, ly + 4);
    });
    ctx.textAlign = 'left';

    // #1 Match polygon (cyan)
    const top1 = result.top_matches[0];
    if (top1) {
      ctx.beginPath();
      dims.forEach((d, i) => {
        const ang = -Math.PI / 2 + (i * 2 * Math.PI) / N;
        const val = (top1.dna[d] ?? 50) / 100;
        const x = cx + Math.cos(ang) * R * val;
        const y = cy + Math.sin(ang) * R * val;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.fillStyle = 'rgba(56, 189, 248, 0.18)';
      ctx.fill();
      ctx.strokeStyle = '#38bdf8';
      ctx.lineWidth = 2.4;
      ctx.stroke();
    }

    // User polygon (amber)
    ctx.beginPath();
    dims.forEach((d, i) => {
      const ang = -Math.PI / 2 + (i * 2 * Math.PI) / N;
      const val = (result.user_dna[d] ?? 50) / 100;
      const x = cx + Math.cos(ang) * R * val;
      const y = cy + Math.sin(ang) * R * val;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.closePath();
    ctx.fillStyle = 'rgba(245, 158, 11, 0.30)';
    ctx.fill();
    ctx.strokeStyle = '#f59e0b';
    ctx.lineWidth = 3;
    ctx.stroke();

    // Right: Top 3 Stable NBA Starter Matches
    ctx.fillStyle = '#34d399';
    ctx.font = 'bold 16px Inter, system-ui, sans-serif';
    ctx.fillText(
      lang === 'zh'
        ? `最契合的 3 位稳定 NBA 首发（匹配池：${result.pool_size}人）`
        : `TOP 3 STABLE NBA STARTER MATCHES (POOL: ${result.pool_size})`,
      620,
      230
    );

    result.top_matches.forEach((m, idx) => {
      const y0 = 255 + idx * 124;
      ctx.fillStyle = idx === 0 ? 'rgba(245, 158, 11, 0.12)' : 'rgba(30, 41, 59, 0.65)';
      ctx.strokeStyle = idx === 0 ? 'rgba(245, 158, 11, 0.6)' : 'rgba(71, 85, 105, 0.6)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(620, y0, 525, 106, 14);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = idx === 0 ? '#f59e0b' : '#94a3b8';
      ctx.font = '900 22px Inter, system-ui, sans-serif';
      ctx.fillText(`#${m.rank}`, 642, y0 + 40);

      ctx.fillStyle = '#ffffff';
      ctx.font = '800 26px Inter, system-ui, sans-serif';
      ctx.fillText(m.full_name, 690, y0 + 40);

      ctx.fillStyle = '#38bdf8';
      ctx.font = '900 26px monospace';
      ctx.textAlign = 'right';
      ctx.fillText(`${m.match_pct.toFixed(1)}%`, 1122, y0 + 40);
      ctx.textAlign = 'left';

      ctx.fillStyle = '#cbd5e1';
      ctx.font = '500 15px Inter, system-ui, sans-serif';
      const sub = `${m.position} · ${m.prime_years} · ${m.prime_stats.ppg} PTS / ${m.prime_stats.rpg} REB / ${m.prime_stats.apg} AST`;
      ctx.fillText(sub, 690, y0 + 68);

      ctx.fillStyle = '#fbbf24';
      ctx.font = '600 14px Inter, system-ui, sans-serif';
      ctx.fillText(lang === 'zh' ? m.archetype_zh : m.archetype_en, 690, y0 + 91);
    });

    // Footer legend
    ctx.fillStyle = '#64748b';
    ctx.font = '500 13px Inter, system-ui, sans-serif';
    ctx.fillText(t('Amber = Your DNA   ·   Cyan = #1 Starter Match   ·   Generated locally by HoopAtlas', '琥珀色 = 你的 DNA   ·   青色 = 最佳首发匹配   ·   HoopAtlas 本地生成'), 54, 636);

    const a = document.createElement('a');
    a.download = `hoopatlas-playstyle-dna.png`;
    a.href = canvas.toDataURL('image/png');
    a.click();
  };

  return (
    <button
      onClick={handleDownload}
      className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/40 text-xs font-bold text-emerald-200 cursor-pointer"
    >
      <Download className="w-3.5 h-3.5" />
      <span>{t('Download PNG Card', '下载球探卡 PNG')}</span>
    </button>
  );
}
