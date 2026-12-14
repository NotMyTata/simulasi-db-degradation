import { useId, useState } from "react";
import { formatUtcTimeOnly, formatUtcTimestamp } from "../utils/time";

export default function MetricChart({
  title,
  unit = "",
  data = [],
  series = [],
  warningLine = null,
  criticalLine = null,
  minZero = true,
}) {
  const gradientPrefix = useId().replace(/:/g, "");
  const [hoverIdx, setHoverIdx] = useState(null);

  const width = 560;
  const height = 190;
  const padLeft = 46;
  const padRight = 14;
  const padTop = 14;
  const padBottom = 26;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const allValues = [];
  for (const item of data) {
    for (const s of series) {
      const val = Number(item[s.key]);
      if (Number.isFinite(val)) allValues.push(val);
    }
  }
  if (warningLine != null && Number.isFinite(warningLine)) allValues.push(warningLine);
  if (criticalLine != null && Number.isFinite(criticalLine)) allValues.push(criticalLine);

  const rawMin = minZero ? 0 : Math.min(...allValues, 0);
  const rawMax = Math.max(...allValues, minZero ? 1 : 0.1);
  const span = Math.max(rawMax - rawMin, 0.001);
  const yMin = minZero ? 0 : rawMin - span * 0.05;
  const yMax = rawMax + span * 0.1;
  const ySpan = Math.max(yMax - yMin, 0.001);

  const toX = (idx) => {
    if (data.length <= 1) return padLeft + plotW / 2;
    return padLeft + (idx / (data.length - 1)) * plotW;
  };

  const toY = (val) => {
    const clamped = Math.max(yMin, Math.min(yMax, val));
    return padTop + plotH - ((clamped - yMin) / ySpan) * plotH;
  };

  const formatVal = (v) => {
    if (v == null || !Number.isFinite(v)) return "0";
    if (Math.abs(v) >= 100) return v.toFixed(0);
    if (Math.abs(v) >= 10) return v.toFixed(1);
    return v.toFixed(2);
  };

  const hoveredItem = hoverIdx != null && data[hoverIdx] ? data[hoverIdx] : null;

  return (
    <section className="chart-card">
      <div className="chart-header">
        <div>
          <h3>{title}</h3>
          <div className="chart-legend">
            {series.map((s) => (
              <span key={s.key} className="legend-item">
                <span className="legend-dot" style={{ backgroundColor: s.color }} />
                {s.label}
              </span>
            ))}
          </div>
        </div>
        {hoveredItem && (
          <div className="chart-hover-readout">
            <span>{formatUtcTimestamp(hoveredItem.collected_at_utc)}</span>
            {series.map((s) => (
              <strong key={s.key} style={{ color: s.color }}>
                {s.label}: {formatVal(Number(hoveredItem[s.key]))}
                {unit}
              </strong>
            ))}
          </div>
        )}
      </div>

      {data.length === 0 ? (
        <div className="chart-empty">Waiting for metric snapshots...</div>
      ) : (
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="chart-svg"
          role="img"
          aria-label={`${title} time series chart`}
          onMouseLeave={() => setHoverIdx(null)}
        >
          {/* Horizontal grid & Y axis labels */}
          {[0, 0.25, 0.5, 0.75, 1].map((t) => {
            const val = yMin + (1 - t) * ySpan;
            const y = padTop + t * plotH;
            return (
              <g key={t}>
                <line
                  x1={padLeft}
                  y1={y}
                  x2={width - padRight}
                  y2={y}
                  className="chart-grid"
                />
                <text x={padLeft - 6} y={y + 3} textAnchor="end" className="chart-axis-text">
                  {formatVal(val)}
                </text>
              </g>
            );
          })}

          {/* Threshold reference lines */}
          {warningLine != null && warningLine >= yMin && warningLine <= yMax && (
            <line
              x1={padLeft}
              y1={toY(warningLine)}
              x2={width - padRight}
              y2={toY(warningLine)}
              className="chart-thresh-warn"
            />
          )}
          {criticalLine != null && criticalLine >= yMin && criticalLine <= yMax && (
            <line
              x1={padLeft}
              y1={toY(criticalLine)}
              x2={width - padRight}
              y2={toY(criticalLine)}
              className="chart-thresh-crit"
            />
          )}

          {/* Series paths */}
          {series.map((s, sIdx) => {
            const pts = data.map((d, idx) => ({
              x: toX(idx),
              y: toY(Number(d[s.key]) || 0),
            }));
            const linePath = pts
              .map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`)
              .join(" ");
            const areaPath = `${linePath} L${pts[pts.length - 1].x.toFixed(1)},${(
              padTop + plotH
            ).toFixed(1)} L${pts[0].x.toFixed(1)},${(padTop + plotH).toFixed(1)} Z`;
            const gradId = `${gradientPrefix}-g-${sIdx}`;

            return (
              <g key={s.key}>
                <defs>
                  <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={s.color} stopOpacity="0.28" />
                    <stop offset="100%" stopColor={s.color} stopOpacity="0.02" />
                  </linearGradient>
                </defs>
                {series.length === 1 && <path d={areaPath} fill={`url(#${gradId})`} />}
                <path
                  d={linePath}
                  fill="none"
                  stroke={s.color}
                  strokeWidth="2.2"
                  strokeLinejoin="round"
                  strokeLinecap="round"
                />
              </g>
            );
          })}

          {/* Hover vertical guideline & markers */}
          {hoverIdx != null && data[hoverIdx] && (
            <g>
              <line
                x1={toX(hoverIdx)}
                y1={padTop}
                x2={toX(hoverIdx)}
                y2={padTop + plotH}
                className="chart-crosshair"
              />
              {series.map((s) => (
                <circle
                  key={s.key}
                  cx={toX(hoverIdx)}
                  cy={toY(Number(data[hoverIdx][s.key]) || 0)}
                  r="4"
                  fill={s.color}
                  stroke="var(--surface)"
                  strokeWidth="1.5"
                />
              ))}
            </g>
          )}

          {/* X-axis UTC timestamps (first, mid, last) */}
          {[0, Math.floor((data.length - 1) / 2), data.length - 1]
            .filter((idx, i, arr) => idx >= 0 && arr.indexOf(idx) === i)
            .map((idx) => (
              <text
                key={idx}
                x={toX(idx)}
                y={height - 6}
                textAnchor={
                  idx === 0 ? "start" : idx === data.length - 1 ? "end" : "middle"
                }
                className="chart-axis-text"
              >
                {formatUtcTimeOnly(data[idx].collected_at_utc)}Z
              </text>
            ))}

          {/* Invisible hover hit targets */}
          {data.map((_, idx) => {
            const sliceW = plotW / Math.max(data.length, 1);
            return (
              <rect
                key={idx}
                x={toX(idx) - sliceW / 2}
                y={padTop}
                width={Math.max(sliceW, 6)}
                height={plotH}
                fill="transparent"
                onMouseEnter={() => setHoverIdx(idx)}
              />
            );
          })}
        </svg>
      )}
    </section>
  );
}
