import React from 'react';
import { Icon } from '../icons/Icon.jsx';

const items = [
  { key: 'overview', label: 'Overview', icon: 'home' },
  { key: 'projects', label: 'Projects', icon: 'grid-3x3' },
  { key: 'alerts', label: 'Alerts', icon: 'bell' },
  { key: 'analytics', label: 'Analytics', icon: 'bar-chart-2' },
  { key: 'ai-insights', label: 'AI Insights', icon: 'brain' },
];

export function Sidebar({ active = 'overview', onSelect, alertCount }) {
  return React.createElement('nav', {
    style: {
      width: 'var(--sidebar-width)', background: '#fff', borderRight: '1px solid var(--border-light)',
      display: 'flex', flexDirection: 'column', justifyContent: 'space-between', fontFamily: 'var(--font-sans)',
    },
  },
    React.createElement('div', null, items.map(it => {
      const isActive = it.key === active;
      return React.createElement('div', {
        key: it.key, onClick: () => onSelect && onSelect(it.key),
        style: {
          width: 80, height: 64, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 4,
          cursor: 'pointer', position: 'relative',
          borderLeft: isActive ? '3px solid var(--brand-navy)' : '3px solid transparent',
          background: isActive ? 'var(--brand-indigo-tint)' : 'transparent',
          color: isActive ? 'var(--brand-navy)' : 'var(--text-secondary)',
        },
      },
        React.createElement('div', { style: { position: 'relative' } },
          React.createElement(Icon, { name: it.icon, size: 20, color: isActive ? 'var(--brand-navy)' : 'var(--text-secondary)' }),
          it.key === 'alerts' && alertCount > 0 && React.createElement('span', {
            style: { position: 'absolute', top: -6, right: -8, background: 'var(--alert-red)', color: '#fff', fontSize: 9, fontWeight: 700, borderRadius: '50%', width: 16, height: 16, display: 'flex', alignItems: 'center', justifyContent: 'center' },
          }, alertCount > 99 ? '99+' : alertCount)),
        React.createElement('span', { style: { fontSize: 10, fontWeight: 500 } }, it.label));
    })),
    React.createElement('div', {
      style: { padding: 16, fontSize: 9, fontStyle: 'italic', color: 'var(--text-disabled)', lineHeight: 1.3 },
    }, 'Monitoring Today for a Stronger Tomorrow.'));
}
