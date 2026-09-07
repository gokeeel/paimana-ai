import React from 'react';

const variants = {
  primary: { background: 'var(--brand-navy)', color: '#fff', border: '1px solid var(--brand-navy)' },
  secondary: { background: '#fff', color: 'var(--text-secondary)', border: '1px solid var(--border-default)' },
  outline: { background: '#fff', color: 'var(--brand-navy)', border: '1px solid var(--brand-navy)' },
  warning: { background: 'var(--risk-elevated)', color: '#fff', border: '1px solid var(--risk-elevated)' },
};
const hoverBg = { primary: 'var(--brand-navy-light)', secondary: '#F5F5F5', outline: 'var(--brand-indigo-tint)', warning: '#D6540A' };

export function Button({ children, variant = 'primary', icon, size = 'md', full, onClick, style, disabled }) {
  const v = variants[variant] || variants.primary;
  const pad = size === 'sm' ? '6px 14px' : '8px 24px';
  return React.createElement('button', {
    onClick,
    disabled,
    style: {
      display: 'inline-flex', alignItems: 'center', gap: 6, justifyContent: 'center',
      fontFamily: 'var(--font-sans)', fontSize: 13, fontWeight: 600,
      padding: pad, borderRadius: 'var(--radius-button)', cursor: disabled ? 'default' : 'pointer',
      width: full ? '100%' : undefined, opacity: disabled ? 0.5 : 1,
      transition: 'background 0.15s ease',
      ...v, ...style,
    },
    onMouseEnter: e => { if (!disabled) e.currentTarget.style.background = hoverBg[variant] || hoverBg.primary; },
    onMouseLeave: e => { if (!disabled) e.currentTarget.style.background = v.background; },
  }, icon, children);
}
