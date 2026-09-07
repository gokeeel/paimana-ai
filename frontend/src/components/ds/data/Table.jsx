import React from 'react';

export function Table({ columns = [], rows = [], onRowClick, selectedRow }) {
  return React.createElement('table', {
    style: { width: '100%', borderCollapse: 'collapse', fontFamily: 'var(--font-sans)' },
  },
    React.createElement('thead', null, React.createElement('tr', { style: { background: 'var(--bg-table-header)' } },
      columns.map(c => React.createElement('th', {
        key: c.key,
        style: {
          textAlign: c.align || 'left', padding: '10px 12px', fontSize: 11, fontWeight: 600,
          color: 'var(--text-body)', textTransform: 'uppercase', letterSpacing: 0.5, whiteSpace: 'nowrap',
        },
      }, c.label)))),
    React.createElement('tbody', null, rows.map((row, i) => React.createElement('tr', {
      key: i, onClick: () => onRowClick && onRowClick(row, i),
      style: {
        borderBottom: '1px solid var(--border-table)', cursor: onRowClick ? 'pointer' : 'default',
        background: selectedRow === i ? 'var(--bg-row-hover)' : 'transparent',
        borderLeft: selectedRow === i ? '3px solid var(--brand-navy)' : '3px solid transparent',
      },
    }, columns.map(c => React.createElement('td', {
      key: c.key, style: { textAlign: c.align || 'left', padding: '10px 12px', fontSize: 12.5, color: 'var(--text-body)', height: 'var(--table-row-height)' },
    }, c.render ? c.render(row) : row[c.key]))))));
}
