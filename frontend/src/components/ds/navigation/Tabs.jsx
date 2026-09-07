import React from 'react';

export function Tabs({ items = [], active, onChange, variant = 'underline' }) {
  if (variant === 'pill') {
    return React.createElement('div', { style: { display: 'flex', gap: 8, fontFamily: 'var(--font-sans)' } },
      items.map(t => React.createElement('button', {
        key: t, onClick: () => onChange && onChange(t),
        style: {
          padding: '8px 16px', borderRadius: 6, border: 'none', fontSize: 13, fontWeight: 600, cursor: 'pointer',
          background: t === active ? 'var(--brand-navy)' : '#F5F5F5',
          color: t === active ? '#fff' : 'var(--text-body)',
        },
      }, t)));
  }
  return React.createElement('div', { style: { display: 'flex', gap: 24, borderBottom: '1px solid var(--border-light)', fontFamily: 'var(--font-sans)' } },
    items.map(t => React.createElement('button', {
      key: t, onClick: () => onChange && onChange(t),
      style: {
        padding: '10px 2px', border: 'none', background: 'transparent', cursor: 'pointer',
        fontSize: 13, fontWeight: 600, color: t === active ? 'var(--brand-navy)' : 'var(--text-muted)',
        borderBottom: t === active ? '2px solid var(--brand-navy)' : '2px solid transparent',
      },
    }, t)));
}
