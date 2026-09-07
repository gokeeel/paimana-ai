import React from 'react';

// Builds a real page-number window around the current page, e.g. [1, '...', 4, 5, 6, '...', 20]
function buildPageWindow(page, totalPages) {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, i) => i + 1);
  }
  const window = new Set([1, totalPages, page, page - 1, page + 1]);
  const sorted = [...window].filter(p => p >= 1 && p <= totalPages).sort((a, b) => a - b);
  const result = [];
  sorted.forEach((p, i) => {
    if (i > 0 && p - sorted[i - 1] > 1) result.push('...');
    result.push(p);
  });
  return result;
}

export function Pagination({ page = 1, totalPages = 1, totalRows = 0, rowsPerPage = 10, onPageChange }) {
  const from = totalRows === 0 ? 0 : (page - 1) * rowsPerPage + 1;
  const to = Math.min(page * rowsPerPage, totalRows);
  const pageWindow = buildPageWindow(page, totalPages);
  const goTo = p => onPageChange && p >= 1 && p <= totalPages && p !== page && onPageChange(p);

  return React.createElement('div', {
    style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontFamily: 'var(--font-sans)', fontSize: 11, color: 'var(--text-muted)' },
  },
    React.createElement('span', null, `Showing ${from}-${to} of ${totalRows.toLocaleString('en-IN')} projects`),
    React.createElement('div', { style: { display: 'flex', gap: 4 } },
      React.createElement('button', {
        onClick: () => goTo(1), disabled: page === 1,
        style: { minWidth: 26, height: 26, borderRadius: 4, border: '1px solid var(--border-default)', cursor: page === 1 ? 'default' : 'pointer', opacity: page === 1 ? 0.4 : 1, background: '#fff', color: 'var(--text-secondary)', fontSize: 11 },
      }, '\u00AB'),
      React.createElement('button', {
        onClick: () => goTo(page - 1), disabled: page === 1,
        style: { minWidth: 26, height: 26, borderRadius: 4, border: '1px solid var(--border-default)', cursor: page === 1 ? 'default' : 'pointer', opacity: page === 1 ? 0.4 : 1, background: '#fff', color: 'var(--text-secondary)', fontSize: 11 },
      }, '\u2039'),
      pageWindow.map((p, i) => p === '...'
        ? React.createElement('span', { key: `ellipsis-${i}`, style: { minWidth: 26, height: 26, display: 'flex', alignItems: 'center', justifyContent: 'center' } }, '...')
        : React.createElement('button', {
            key: p, onClick: () => goTo(p),
            style: {
              minWidth: 26, height: 26, borderRadius: 4, border: '1px solid var(--border-default)', cursor: 'pointer',
              background: p === page ? 'var(--brand-navy)' : '#fff', color: p === page ? '#fff' : 'var(--text-secondary)',
              fontSize: 11, fontWeight: 500,
            },
          }, p)),
      React.createElement('button', {
        onClick: () => goTo(page + 1), disabled: page === totalPages,
        style: { minWidth: 26, height: 26, borderRadius: 4, border: '1px solid var(--border-default)', cursor: page === totalPages ? 'default' : 'pointer', opacity: page === totalPages ? 0.4 : 1, background: '#fff', color: 'var(--text-secondary)', fontSize: 11 },
      }, '\u203A'),
      React.createElement('button', {
        onClick: () => goTo(totalPages), disabled: page === totalPages,
        style: { minWidth: 26, height: 26, borderRadius: 4, border: '1px solid var(--border-default)', cursor: page === totalPages ? 'default' : 'pointer', opacity: page === totalPages ? 0.4 : 1, background: '#fff', color: 'var(--text-secondary)', fontSize: 11 },
      }, '\u00BB')),
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 6 } },
      'Rows per page', React.createElement('span', { style: { fontWeight: 600, color: 'var(--text-secondary)' } }, rowsPerPage)));
}
