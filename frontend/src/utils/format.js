/**
 * Common formatting utilities for data display
 */

export function formatCurrency(value, decimals = 2) {
  if (value === null || value === undefined) return '₹ 0';
  return `₹ ${value.toFixed(decimals)}`;
}

export function formatPercent(value, decimals = 1) {
  if (value === null || value === undefined) return '0%';
  return `${value.toFixed(decimals)}%`;
}

export function formatNumber(value) {
  if (value === null || value === undefined) return '0';
  return value.toLocaleString('en-IN');
}

export function formatDate(dateString) {
  if (!dateString) return '';
  try {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-IN', { year: 'numeric', month: 'short', day: 'numeric' });
  } catch {
    return dateString;
  }
}

export function formatMonth(monthString) {
  if (!monthString) return '';
  // Expected format: "2026-07" or "Jul 2026"
  if (monthString.includes('-')) {
    const [year, month] = monthString.split('-');
    const date = new Date(parseInt(year), parseInt(month) - 1);
    return date.toLocaleDateString('en-IN', { year: 'numeric', month: 'short' });
  }
  return monthString;
}

export function getRiskColor(riskScore) {
  if (riskScore >= 75) return 'var(--risk-critical)';
  if (riskScore >= 50) return 'var(--risk-elevated)';
  return 'var(--risk-stable)';
}

export function getRiskTier(riskScore) {
  if (riskScore >= 75) return 'red';
  if (riskScore >= 50) return 'amber';
  return 'green';
}

export function truncate(text, length = 50) {
  if (!text) return '';
  return text.length > length ? `${text.substring(0, length)}...` : text;
}

export function formatDelta(value) {
  if (!value) return '0%';
  const sign = value > 0 ? '+' : '';
  return `${sign}${value.toFixed(1)}%`;
}
