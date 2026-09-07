import React from 'react';
import { Icon } from '../icons/Icon.jsx';

export function AIInsightCard({ text, boldTerms = [], cta = 'View Projects \u2192' }) {
  const parts = [];
  let remaining = text;
  boldTerms.forEach(term => {
    const idx = remaining.indexOf(term);
    if (idx === -1) return;
    parts.push(remaining.slice(0, idx));
    parts.push(React.createElement('b', { key: term, style: { fontWeight: 700, color: 'var(--text-body)' } }, term));
    remaining = remaining.slice(idx + term.length);
  });
  parts.push(remaining);
  return React.createElement('div', {
    style: { background: '#fff', borderRadius: 'var(--radius-card)', boxShadow: 'var(--shadow-card)', padding: 'var(--card-padding)', fontFamily: 'var(--font-sans)' },
  },
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 } },
      React.createElement(Icon, { name: 'lightbulb', size: 18, color: '#FBC02D' }),
      React.createElement('span', { style: { fontSize: 14, fontWeight: 700, color: 'var(--brand-navy)' } }, 'AI Insight')),
    React.createElement('p', { style: { fontSize: 12, color: 'var(--text-body)', lineHeight: 1.5, margin: 0 } }, ...parts),
    React.createElement('a', { style: { fontSize: 12, color: 'var(--info-blue)', fontWeight: 500, display: 'inline-block', marginTop: 10, cursor: 'pointer' } }, cta));
}
