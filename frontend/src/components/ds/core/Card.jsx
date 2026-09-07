import React from 'react';

export function Card({ children, title, icon, action, accent, style, bodyStyle }) {
  return React.createElement('div', {
    style: {
      background: 'var(--bg-card)', borderRadius: 'var(--radius-card)',
      boxShadow: 'var(--shadow-card)', padding: 'var(--card-padding)',
      borderLeft: accent ? `3px solid ${accent}` : undefined,
      fontFamily: 'var(--font-sans)', ...style,
    },
  },
    (title || action) && React.createElement('div', {
      style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 },
    },
      React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 8 } },
        icon, title && React.createElement('span', {
          style: { fontSize: 14, fontWeight: 700, color: 'var(--brand-navy)' },
        }, title)),
      action),
    React.createElement('div', { style: bodyStyle }, children));
}
