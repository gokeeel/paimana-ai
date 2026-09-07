import React from 'react';

export function Select({ label, placeholder = 'All', options = [], value, onChange, width }) {
  return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 4, width } },
    label && React.createElement('label', {
      style: { fontFamily: 'var(--font-sans)', fontSize: 11, fontWeight: 600, color: 'var(--text-body)' },
    }, label),
    React.createElement('select', {
      value: value ?? '',
      onChange: e => onChange && onChange(e.target.value),
      style: {
        height: 'var(--input-height)', border: '1px solid var(--border-default)',
        borderRadius: 'var(--radius-input)', padding: '0 12px', fontFamily: 'var(--font-sans)',
        fontSize: 13, color: value ? 'var(--text-body)' : 'var(--text-muted)', background: '#fff',
        appearance: 'none', cursor: 'pointer',
      },
    },
      React.createElement('option', { value: '' }, placeholder),
      options.map(o => React.createElement('option', { key: o, value: o }, o))));
}
