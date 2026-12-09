import { useState } from "react";

const EMOTION_LEVEL = {
  melancholic: 26,
  calm: 38,
  neutral: 52,
  excited: 78,
  dramatic: 92,
};

export function EmotionalArcChart({ items, shotsById, activePlayIndex, onSelectIndex }) {
  const [hovered, setHovered] = useState(null);
  const included = (items || []).filter((it) => it.included && shotsById[it.shot_id]);

  if (included.length < 2) return null;

  const width = 640;
  const height = 150;
  const padX = 28;
  const padY = 22;
  const plotW = width - padX * 2;
  const plotH = height - padY * 2;

  const points = included.map((item, idx) => {
    const shot = shotsById[item.shot_id];
    const x = padX + (idx / Math.max(1, included.length - 1)) * plotW;
    const energy = EMOTION_LEVEL[shot.emotion] ?? 52;
    const qualityBoost = (shot.quality_score - 50) * 0.15;
    const val = Math.max(10, Math.min(98, energy + qualityBoost));
    const y = padY + plotH - (val / 100) * plotH;
    const qY = padY + plotH - (Math.max(5, Math.min(100, shot.quality_score)) / 100) * plotH;
    return { x, y, qY, val: Math.round(val), item, shot, idx };
  });

  const linePath = points
    .map((p, i) => {
      if (i === 0) return `M ${p.x} ${p.y}`;
      const prev = points[i - 1];
      const cx = (prev.x + p.x) / 2;
      return `C ${cx} ${prev.y}, ${cx} ${p.y}, ${p.x} ${p.y}`;
    })
    .join(" ");

  const areaPath = `${linePath} L ${points[points.length - 1].x} ${height - padY} L ${points[0].x} ${height - padY} Z`;
  const qualityPath = points.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.qY}`).join(" ");

  const activePoint = hovered !== null ? points[hovered] : points[activePlayIndex] || points[0];

  return (
    <div className="arc-card">
      <div className="arc-header">
        <div>
          <span className="panel-title" style={{ marginBottom: 0 }}>
            Emotional Arc & Quality Trajectory
          </span>
          <span className="muted" style={{ fontSize: "0.76rem", marginLeft: "0.6rem" }}>
            Updates live as you reorder shots
          </span>
        </div>
        {activePoint && (
          <div className="arc-readout mono">
            <span>#{activePoint.idx + 1} {activePoint.item.story_role}</span>
            <span>· {activePoint.shot.emotion.toUpperCase()}</span>
            <span>· ENERGY {activePoint.val}%</span>
            <span>· QUAL {activePoint.shot.quality_score}</span>
          </div>
        )}
      </div>

      <svg viewBox={`0 0 ${width} ${height}`} className="arc-svg" role="img" aria-label="Story emotional arc graph">
        <defs>
          <linearGradient id="arcFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--accent)" stopOpacity="0.42" />
            <stop offset="100%" stopColor="var(--accent-2)" stopOpacity="0.02" />
          </linearGradient>
          <linearGradient id="arcStroke" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="var(--accent)" />
            <stop offset="100%" stopColor="var(--accent-2)" />
          </linearGradient>
        </defs>

        {[25, 50, 75].map((pct) => {
          const gy = padY + plotH - (pct / 100) * plotH;
          return (
            <line
              key={pct}
              x1={padX}
              y1={gy}
              x2={width - padX}
              y2={gy}
              stroke="var(--border)"
              strokeDasharray="4 4"
            />
          );
        })}

        <path d={areaPath} fill="url(#arcFill)" />
        <path d={qualityPath} fill="none" stroke="var(--success)" strokeWidth="1.5" strokeDasharray="4 3" opacity="0.65" />
        <path d={linePath} fill="none" stroke="url(#arcStroke)" strokeWidth="3" strokeLinecap="round" />

        {points.map((p) => {
          const isActive = p.idx === activePlayIndex || p.idx === hovered;
          return (
            <g
              key={p.item.shot_id}
              style={{ cursor: "pointer" }}
              onMouseEnter={() => setHovered(p.idx)}
              onMouseLeave={() => setHovered(null)}
              onClick={() => onSelectIndex && onSelectIndex(p.idx)}
            >
              <circle
                cx={p.x}
                cy={p.y}
                r={isActive ? 6.5 : 4.2}
                fill={isActive ? "var(--accent-2)" : "var(--surface-solid)"}
                stroke="var(--accent)"
                strokeWidth="2.4"
              />
            </g>
          );
        })}
      </svg>

      <div className="arc-legend">
        <span><i className="legend-dot" style={{ background: "var(--accent)" }} /> Emotional Energy</span>
        <span><i className="legend-dot" style={{ background: "var(--success)" }} /> Visual Quality</span>
      </div>
    </div>
  );
}
