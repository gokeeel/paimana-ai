import React from 'react';
import { Icon } from '../icons/Icon.jsx';

export function AlertTypeCard({ icon, color, bg, count, label, delta }) {
  return React.createElement('div', {
    style: { background: bg, borderRadius: 'var(--radius-card)', padding: 'var(--card-padding)', fontFamily: 'var(--font-sans)', flex: 1, display: 'flex', flexDirection: 'column', gap: 6 },
  },
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between' } },
      React.createElement(Icon, { name: icon, size: 24, color }),
      React.createElement('span', { style: { color, fontSize: 14 } }, '\u203A')),
    React.createElement('span', { style: { fontSize: 28, fontWeight: 700, color } }, count),
    React.createElement('span', { style: { fontSize: 12, fontWeight: 600, color } }, label),
    delta && React.createElement('span', { style: { fontSize: 11, color } }, '\u2191 ' + delta));
}
