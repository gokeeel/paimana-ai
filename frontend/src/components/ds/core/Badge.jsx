import React from 'react';

const tiers = {
  high: { color: 'var(--risk-critical)', bg: 'var(--risk-critical-bg)', label: 'High' },
  medium: { color: 'var(--risk-elevated-strong)', bg: 'var(--risk-elevated-bg)', label: 'Medium' },
  low: { color: 'var(--risk-stable)', bg: 'var(--risk-stable-bg)', label: 'Low' },
  info: { color: 'var(--info-blue)', bg: 'var(--info-blue-bg)', label: 'Info' },
};

export function Badge({ tier = 'high', label, withDot = true, style }) {
  const t = tiers[tier] || tiers.high;
  return React.createElement('span', {
    style: {
      display: 'inline-flex', alignItems: 'center', gap: 5,
      fontFamily: 'var(--font-sans)', fontSize: 11, fontWeight: 600,
      color: t.color, background: t.bg, borderRadius: 'var(--radius-badge)',
      padding: '4px 10px', lineHeight: 1.2, ...style,
    },
  }, withDot && React.createElement('span', {
    style: { width: 6, height: 6, borderRadius: '50%', background: t.color, flexShrink: 0 },
  }), label || t.label);
}

export function Pill({ children, color = 'var(--brand-navy)', bg = 'var(--brand-indigo-tint)', style }) {
  return React.createElement('span', {
    style: {
      display: 'inline-flex', alignItems: 'center',
      fontFamily: 'var(--font-sans)', fontSize: 10, fontWeight: 500,
      color, background: bg, borderRadius: 'var(--radius-pill)', padding: '4px 12px', ...style,
    },
  }, children);
}
