import React from 'react';

export function ProgressBar({ value = 0, height = 6, fillColor = 'var(--info-teal)', trackColor = 'var(--border-light)', width = 60, showLabel }) {
  return React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 8 } },
    React.createElement('div', { style: { width, height, borderRadius: height / 2, background: trackColor, overflow: 'hidden' } },
      React.createElement('div', { style: { width: `${value}%`, height: '100%', background: fillColor, borderRadius: height / 2 } })),
    showLabel && React.createElement('span', { style: { fontFamily: 'var(--font-sans)', fontSize: 11, color: 'var(--text-body)', fontWeight: 600 } }, `${value}%`));
}
