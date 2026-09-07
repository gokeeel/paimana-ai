import React from 'react';
import { Icon } from '../icons/Icon.jsx';

export function MetricCard({ icon, iconColor = 'var(--brand-navy)', iconBg = 'var(--brand-indigo-tint)', label, value, subLabel, delta, deltaUp = true, accent }) {
  // Auto-detect direction from a leading +/- or numeric sign in delta string
  const isPositive = typeof delta === 'string'
    ? !delta.trim().startsWith('-')
    : deltaUp;
  // Suppress "0.0% vs. last month" — it adds no information
  const showDelta = delta && !/^[+\-]?\s*0\.0%/.test(delta.trim());
  const deltaColor = isPositive ? 'var(--risk-stable)' : 'var(--risk-critical)';
  const deltaArrow = isPositive ? '↑' : '↓';
  return React.createElement('div', {
    style: {
      background: 'var(--bg-card)', borderRadius: 'var(--radius-card)', boxShadow: 'var(--shadow-card)',
      padding: 'var(--card-padding)', fontFamily: 'var(--font-sans)', flex: 1,
      borderLeft: accent ? `3px solid ${accent}` : undefined,
    },
  },
    React.createElement('div', {
      style: { width: 44, height: 44, borderRadius: '50%', background: iconBg, display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 12 },
    }, React.createElement(Icon, { name: icon, size: 22, color: iconColor })),
    React.createElement('div', { style: { fontSize: 11, fontWeight: 500, color: accent || 'var(--text-secondary)' } }, label),
    React.createElement('div', { style: { display: 'flex', alignItems: 'baseline', gap: 6 } },
      React.createElement('span', { style: { fontSize: 32, fontWeight: 700, color: accent || 'var(--brand-navy)' } }, value),
      subLabel && React.createElement('span', { style: { fontSize: 12, color: 'var(--text-secondary)' } }, subLabel)),
    showDelta && React.createElement('div', { style: { fontSize: 11, fontWeight: 500, color: deltaColor, marginTop: 4 } },
      deltaArrow + ' ' + delta));
}
