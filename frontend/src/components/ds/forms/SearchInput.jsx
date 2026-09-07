import React from 'react';

export function SearchInput({ placeholder = 'Search...', value, onChange, width = 300 }) {
  return React.createElement('div', {
    style: {
      display: 'flex', alignItems: 'center', gap: 8, width, height: 'var(--input-height)',
      border: '1px solid var(--border-default)', borderRadius: 'var(--radius-pill)',
      padding: '0 14px', background: '#fff',
    },
  },
    React.createElement('span', { style: { color: 'var(--text-disabled)', fontSize: 14 } }, '\u2315'),
    React.createElement('input', {
      value, placeholder, onChange: e => onChange && onChange(e.target.value),
      style: {
        border: 'none', outline: 'none', fontFamily: 'var(--font-sans)', fontSize: 12,
        color: 'var(--text-body)', width: '100%', background: 'transparent',
      },
    }));
}
