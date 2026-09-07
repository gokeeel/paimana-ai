import React from 'react';

export function HBarChart({ data, max, color = 'var(--sector-bar-gradient)', valueFmt = v => v }) {
  const m = max || Math.max(...data.map(d => d.count ?? d.value));
  return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 7 } },
    data.map((d, i) => {
      const v = d.count ?? d.value;
      return React.createElement('div', { key: `${d.name || d.label}-${i}`, style: { display: 'grid', gridTemplateColumns: '150px 1fr 46px', alignItems: 'center', gap: 8 } },
        React.createElement('span', { style: { fontSize: 11, color: 'var(--text-body)', textAlign: 'right' } }, d.name || d.label),
        React.createElement('div', { style: { height: 18, background: 'var(--border-table)', borderRadius: 2 } },
          React.createElement('div', { style: { height: '100%', width: `${(v / m) * 100}%`, background: color, borderRadius: 2 } })),
        React.createElement('span', { style: { fontSize: 11, fontWeight: 600, color: 'var(--brand-navy)' } }, valueFmt(v)));
    }));
}

export function DonutChart({ segments, centerLabel, centerSub, size = 140 }) {
  const total = segments.reduce((s, x) => s + x.value, 0);
  let acc = 0;
  const r = size / 2, cx = size / 2, cy = size / 2, stroke = size * 0.22;
  const circ = 2 * Math.PI * (r - stroke / 2);
  return React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 16 } },
    React.createElement('div', { style: { position: 'relative', width: size, height: size } },
      React.createElement('svg', { width: size, height: size, viewBox: `0 0 ${size} ${size}` },
        segments.map(s => {
          const frac = s.value / total;
          const dash = frac * circ;
          const offset = acc * circ;
          acc += frac;
          return React.createElement('circle', {
            key: s.label, cx, cy, r: r - stroke / 2, fill: 'none', stroke: s.color, strokeWidth: stroke,
            strokeDasharray: `${dash} ${circ - dash}`, strokeDashoffset: -offset,
            transform: `rotate(-90 ${cx} ${cy})`,
          });
        })),
      React.createElement('div', { style: { position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' } },
        React.createElement('span', { style: { fontSize: 18, fontWeight: 700, color: 'var(--brand-navy)' } }, centerLabel),
        React.createElement('span', { style: { fontSize: 9, color: 'var(--text-muted)' } }, centerSub))),
    React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 6 } },
      segments.map(s => React.createElement('div', { key: s.label, style: { display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, color: 'var(--text-body)' } },
        React.createElement('span', { style: { width: 8, height: 8, borderRadius: '50%', background: s.color, flexShrink: 0 } }),
        `${s.label} \u2014 ${s.value} (${Math.round(s.value / total * 100)}%)`))));
}

export function LineChart({ series, width = 320, height = 160, yMax, xLabels, thresholdY, thresholdLabel, showLegend = true, yAxisLabel, markerIndex, markerLabel }) {
  const padL = 38, padB = 22, padT = showLegend ? 24 : 10, padR = 16;
  const allVals = series.flatMap(s => s.points);
  const maxY = yMax || Math.max(...allVals) * 1.15;
  const n = series[0].points.length;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;
  const toXY = (i, v) => [padL + (n > 1 ? (i / (n - 1)) * plotW : 0), padT + plotH - (v / maxY) * plotH];
  const ticks = [0, 0.25, 0.5, 0.75, 1];
  return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 4 } },
    showLegend && React.createElement('div', { style: { display: 'flex', gap: 14, flexWrap: 'wrap' } },
      series.map(s => React.createElement('span', { key: s.label, style: { display: 'flex', alignItems: 'center', gap: 5, fontSize: 10.5, color: 'var(--text-secondary)' } },
        React.createElement('span', { style: { display: 'inline-block', width: 14, borderTop: `2px ${s.dashed ? 'dashed' : 'solid'} ${s.color}` } }),
        s.label))),
    React.createElement('svg', { width, height, style: { overflow: 'visible' } },
      ticks.map(f => React.createElement('g', { key: f },
        React.createElement('line', { x1: padL, x2: width - padR, y1: padT + plotH - f * plotH, y2: padT + plotH - f * plotH, stroke: 'var(--border-light)', strokeDasharray: '3,3' }),
        React.createElement('text', { x: padL - 6, y: padT + plotH - f * plotH + 3, fontSize: 9, fill: 'var(--text-secondary)', textAnchor: 'end' }, Math.round(f * maxY)))),
      thresholdY != null && React.createElement('g', null,
        React.createElement('line', { x1: padL, x2: width - padR, y1: padT + plotH - (thresholdY / maxY) * plotH, y2: padT + plotH - (thresholdY / maxY) * plotH, stroke: 'var(--risk-critical)', strokeDasharray: '4,3' }),
        thresholdLabel && React.createElement('text', { x: width - padR, y: padT + plotH - (thresholdY / maxY) * plotH - 4, fontSize: 9, fill: 'var(--risk-critical)', textAnchor: 'end' }, thresholdLabel)),
      series.map(s => {
        const pts = s.points.map((v, i) => toXY(i, v));
        if (!s.area) return null;
        const d = pts.map((p, i) => (i === 0 ? 'M' : 'L') + p[0] + ',' + p[1]).join(' ') + ` L${pts[pts.length - 1][0]},${padT + plotH} L${pts[0][0]},${padT + plotH} Z`;
        return React.createElement('path', { key: 'area-' + s.label, d, fill: s.color, opacity: 0.08 });
      }),
      markerIndex != null && React.createElement('g', null,
        React.createElement('line', { x1: toXY(markerIndex, 0)[0], x2: toXY(markerIndex, 0)[0], y1: padT, y2: padT + plotH, stroke: 'var(--text-muted)', strokeDasharray: '3,3' }),
        markerLabel && React.createElement('text', { x: toXY(markerIndex, 0)[0], y: padT - 6, fontSize: 9, fill: 'var(--text-secondary)', textAnchor: 'middle' }, markerLabel)),
      series.map(s => {
        const pts = s.points.map((v, i) => toXY(i, v));
        const d = pts.map((p, i) => (i === 0 ? 'M' : 'L') + p[0] + ',' + p[1]).join(' ');
        return React.createElement('g', { key: s.label },
          React.createElement('path', { d, fill: 'none', stroke: s.color, strokeWidth: 2, strokeDasharray: s.dashed ? '6,4' : undefined }),
          // Dots + value labels on every point
          pts.map((p, i) => React.createElement('g', { key: i },
            React.createElement('circle', { cx: p[0], cy: p[1], r: 3, fill: '#fff', stroke: s.color, strokeWidth: 1.5 }),
            React.createElement('text', {
              x: p[0], y: p[1] - 7, fontSize: 8.5, fill: s.color,
              textAnchor: 'middle', fontWeight: 600,
            }, s.points[i] % 1 === 0 ? s.points[i] : s.points[i].toFixed(1))
          )));
      }),
      xLabels && xLabels.map((l, i) => React.createElement('text', {
        key: l, x: padL + (n > 1 ? (i / (n - 1)) * plotW : 0), y: height - 6, fontSize: 9, fill: 'var(--text-secondary)', textAnchor: 'middle',
      }, l))),
    yAxisLabel && React.createElement('div', { style: { fontSize: 9, color: 'var(--text-muted)', marginLeft: padL } }, yAxisLabel));
}

export function Waterfall({ data }) {
  const maxAbs = Math.max(...data.map(d => Math.abs(d.value)));
  return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 10 } },
    data.map(d => {
      const pos = d.value >= 0;
      const pct = Math.abs(d.value) / maxAbs * 48;
      return React.createElement('div', { key: d.label, style: { display: 'flex', alignItems: 'center', gap: 8 } },
        React.createElement('span', { style: { width: 150, flexShrink: 0, fontSize: 10.5, color: 'var(--text-body)', textAlign: 'right', lineHeight: 1.3 } }, d.label),
        React.createElement('div', { style: { flex: 1, position: 'relative', height: 16 } },
          React.createElement('div', {
            style: {
              position: 'absolute', height: 16, borderRadius: 2, top: 0,
              left: pos ? '50%' : `${50 - pct}%`, width: `${pct}%`,
              background: pos ? 'var(--risk-critical)' : 'var(--info-blue)',
            },
          })),
        React.createElement('span', { style: { width: 40, flexShrink: 0, fontSize: 10.5, fontWeight: 600, color: pos ? 'var(--risk-critical)' : 'var(--info-blue)' } }, (pos ? '+' : '') + d.value));
    }));
}

export function GroupedBarChart({ groups, seriesLabels, seriesColors, yMax, height = 170, barWidth = 15, gap = 5, groupGap = 26, valueFmt = v => v }) {
  const max = yMax || Math.max(...groups.flatMap(g => g.values)) * 1.18;
  const n = seriesLabels.length;
  const groupWidth = n * barWidth + (n - 1) * gap;
  const plotH = height - 24;
  const width = groups.length * (groupWidth + groupGap) + groupGap;
  return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 8 } },
    React.createElement('div', { style: { display: 'flex', gap: 14 } },
      seriesLabels.map((l, i) => React.createElement('span', { key: l, style: { display: 'flex', alignItems: 'center', gap: 5, fontSize: 10.5, color: 'var(--text-secondary)' } },
        React.createElement('span', { style: { width: 9, height: 9, background: seriesColors[i], borderRadius: 2 } }), l))),
    React.createElement('svg', { width, height, style: { overflow: 'visible' } },
      groups.map((g, gi) => React.createElement('g', { key: g.label },
        g.values.map((v, i) => {
          const barH = (v / max) * plotH;
          const x = groupGap + gi * (groupWidth + groupGap) + i * (barWidth + gap);
          const y = plotH - barH;
          return React.createElement('g', { key: i },
            React.createElement('rect', { x, y, width: barWidth, height: barH, fill: seriesColors[i], rx: 2 }),
            React.createElement('text', { x: x + barWidth / 2, y: y - 4, fontSize: 9, fill: 'var(--text-body)', textAnchor: 'middle' }, valueFmt(v)));
        }),
        React.createElement('text', { x: groupGap + gi * (groupWidth + groupGap) + groupWidth / 2, y: height - 6, fontSize: 9.5, fill: 'var(--text-secondary)', textAnchor: 'middle' }, g.label)))));
}


export function IndiaMapPlaceholder({ width = 260, states, getColor, legend }) {
  const list = states || [
    { code: 'J&K', v: 3 }, { code: 'MH', v: 5 }, { code: 'MP', v: 4 }, { code: 'DL', v: 5 },
    { code: 'TG', v: 4 }, { code: 'UP', v: 5 }, { code: 'AP', v: 3 }, { code: 'TN', v: 2 },
    { code: 'KL', v: 2 }, { code: 'GJ', v: 3 }, { code: 'RJ', v: 2 }, { code: 'WB', v: 3 },
  ];
  const defaultScale = v => ['#ECEFF1', '#B0BEC5', '#90A4AE', '#546E7A', '#263238'][v - 1];
  const colorFor = getColor || (s => defaultScale(s.v));
  return React.createElement('div', null,
    React.createElement('div', { style: { display: 'flex', gap: 12 } },
      React.createElement('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 6, width } },
        list.map(s => React.createElement('div', {
          key: s.code,
          style: { background: colorFor(s), color: '#fff', fontSize: 10, fontWeight: 600, borderRadius: 4, height: 32, display: 'flex', alignItems: 'center', justifyContent: 'center' },
          title: `${s.code}: illustrative grid tile, not a geographic boundary`,
        }, s.code))),
      legend && React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 5 } },
        legend.map(l => React.createElement('div', { key: l.label, style: { display: 'flex', alignItems: 'center', gap: 5, fontSize: 9.5, color: 'var(--text-body)' } },
          React.createElement('span', { style: { width: 8, height: 8, borderRadius: '50%', background: l.color, flexShrink: 0 } }), l.label)))),
    React.createElement('div', { style: { fontSize: 9, color: 'var(--text-disabled)', marginTop: 6, fontStyle: 'italic' } }, 'Illustrative state grid \u2014 swap for a real India choropleth (topoJSON) in production'));
}

window.PaimanaCharts = { HBarChart, DonutChart, LineChart, Waterfall, GroupedBarChart, IndiaMapPlaceholder };
