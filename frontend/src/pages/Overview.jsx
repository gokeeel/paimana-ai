import React from 'react';
import { Card } from '../components/ds/core/Card.jsx';
import { MetricCard } from '../components/ds/data/MetricCard.jsx';
import { Badge } from '../components/ds/core/Badge.jsx';
import { Table } from '../components/ds/data/Table.jsx';
import { Icon } from '../components/ds/icons/Icon.jsx';
import { HBarChart, LineChart } from '../components/charts.jsx';
import IndiaChoropleth from '../components/IndiaChoropleth.jsx';
import { portfolioAPI } from '../services/api';
import { useFetch } from '../hooks/useFetch';
import { toBadgeTier } from '../utils/riskTier';


// Sector + Ministry stacked in one panel
function SectorMinistryTabs({ sectors, ministries }) {
  const sectorData = (sectors?.sectors || []).map(s => ({ name: s.sector, count: s.count }));
  const ministryData = ministries.map(m => ({ name: m.short_name, count: m.count, title: m.ministry }));

  if (!sectorData.length && !ministryData.length) {
    return React.createElement('div', { style: { padding: '24px', textAlign: 'center', color: 'var(--text-secondary)' } }, 'Loading...');
  }

  function BarList({ data, color = 'var(--sector-bar-gradient)' }) {
    const maxCount = Math.max(...data.map(d => d.count), 1);
    return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 5 } },
      data.map((d, i) =>
        React.createElement('div', { key: `${d.name}-${i}`, style: { display: 'grid', gridTemplateColumns: '150px 1fr 46px', alignItems: 'center', gap: 8 } },
          React.createElement('span', {
            title: d.title || d.name,
            style: { fontSize: 11, color: 'var(--text-body)', textAlign: 'right', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' },
          }, d.name),
          React.createElement('div', { style: { height: 16, background: 'var(--border-table)', borderRadius: 2 } },
            React.createElement('div', { style: { height: '100%', width: `${(d.count / maxCount) * 100}%`, background: color, borderRadius: 2 } })
          ),
          React.createElement('span', { style: { fontSize: 11, fontWeight: 600, color: 'var(--brand-navy)' } }, d.count)
        )
      )
    );
  }

  return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 12 } },
    // Sector
    sectorData.length > 0 && React.createElement(BarList, { data: sectorData }),

    // Divider + Ministry header
    ministryData.length > 0 && React.createElement('div', null,
      React.createElement('div', { style: { borderTop: '1px solid var(--border-light)', marginBottom: 10 } }),
      React.createElement('div', { style: { fontSize: 10, fontWeight: 700, letterSpacing: '0.06em', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: 8 } }, 'By Ministry'),
      React.createElement(BarList, { data: ministryData, color: 'var(--brand-navy)' })
    )
  );
}

export default function Overview({ onNavigate }) {
  const { data: summary } = useFetch(() => portfolioAPI.getSummary());
  const { data: changes } = useFetch(() => portfolioAPI.getChanges());
  const { data: topRiskiest } = useFetch(() => portfolioAPI.getTopRiskiest(5));
  const { data: sectors } = useFetch(() => portfolioAPI.getSectorDistribution());
  const { data: riskTrend } = useFetch(() => portfolioAPI.getRiskTrend());
  const { data: mapData } = useFetch(() => portfolioAPI.getMapData());

  return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 16 } },
    // Metric Cards
    React.createElement('div', { style: { display: 'flex', gap: 16 } },
      React.createElement(MetricCard, {
        icon: 'layers', iconColor: 'var(--info-teal)', iconBg: 'var(--info-teal-bg)',
        label: 'Total Projects', value: summary ? (summary.total_projects || 0).toLocaleString() : '—',
        delta: summary ? `${(summary.total_projects_delta_pct || 0).toFixed(1)}% vs. last month` : '',
      }),
      React.createElement(MetricCard, {
        icon: 'indian-rupee', iconColor: 'var(--info-blue)', iconBg: 'var(--info-blue-bg)',
        label: 'Revised Cost', value: summary ? `₹ ${(summary.revised_cost_lakh_cr || 0).toFixed(2)}` : '—',
        subLabel: 'Lakh Crore', delta: summary ? `${(summary.revised_cost_delta_pct || 0).toFixed(1)}% vs. last month` : '',
      }),
      React.createElement(MetricCard, {
        icon: 'bar-chart-2', iconColor: 'var(--risk-stable)', iconBg: 'var(--risk-stable-bg)',
        label: 'Cumulative Expenditure', value: summary ? `₹ ${(summary.cumulative_expenditure_lakh_cr || 0).toFixed(2)}` : '—',
        subLabel: 'Lakh Crore', delta: summary ? `${(summary.expenditure_delta_pct || 0).toFixed(1)}% vs. last month` : '',
      }),
      React.createElement(MetricCard, {
        icon: 'alert-triangle', iconColor: 'var(--risk-critical)', iconBg: 'var(--risk-critical-bg)',
        label: 'Projects at Risk', value: summary ? (summary.projects_at_risk || 0).toLocaleString() : '—',
        delta: summary ? `${(summary.projects_at_risk_delta_pct || 0).toFixed(1)}% vs. last month` : '', accent: 'var(--risk-critical)',
      })),

    // What Changed
    changes && React.createElement(Card, null,
      React.createElement('div', { style: { display: 'flex', gap: 24, alignItems: 'flex-start' } },
        React.createElement('div', { style: { width: 200, flexShrink: 0 } },
          React.createElement('div', { style: { fontSize: 15, fontWeight: 700, color: 'var(--brand-navy)', marginTop: 0 } }, 'What Changed This Month?'),
          React.createElement('div', { style: { fontSize: 11, color: 'var(--text-muted)' } }, 'Key movements in project risk status')),
        [
          { n: changes.moved_to_high_risk, label: 'Projects newly stalled this month', color: 'var(--risk-critical)', bg: 'var(--risk-critical-bg)' },
          { n: changes.newly_at_risk, label: 'Projects newly past deadline', color: 'var(--risk-elevated)', bg: 'var(--risk-elevated-bg)' },
          { n: changes.stalled_overdue, label: 'Currently stalled & overdue', color: 'var(--text-secondary)', bg: '#F5F5F5' },
          { n: changes.new_cost_escalation, label: 'New cost escalations (>20%)', color: 'var(--risk-elevated)', bg: 'var(--risk-elevated-bg)' },
          { n: changes.improved, label: 'Projects with progress gains (>5pp)', color: 'var(--risk-stable)', bg: 'var(--risk-stable-bg)' },
        ].map(c => React.createElement('div', { key: c.label, style: { flex: 1, background: c.bg, borderRadius: 8, padding: 12 } },
          React.createElement('div', { style: { fontSize: 24, fontWeight: 700, color: c.color } }, c.n),
          React.createElement('div', { style: { fontSize: 11, color: 'var(--text-secondary)' } }, c.label))))),

    // Top Riskiest & Sectors
    React.createElement('div', { style: { display: 'flex', gap: 16 } },
      React.createElement(Card, {
        title: 'Top 5 Riskiest Projects',
        action: React.createElement('a', { style: { fontSize: 12, color: 'var(--info-blue)', cursor: 'pointer' }, onClick: () => onNavigate && onNavigate('projects') }, 'View All →'),
        style: { flex: 1.2 },
      },
        topRiskiest?.projects?.length > 0 ? React.createElement(Table, {
          columns: [
            { key: 'project_name', label: 'Project Name' },
            { key: 'ministry', label: 'Ministry' },
            { key: 'state', label: 'State' },
            { key: 'risk_score', label: 'Risk Score', align: 'center', render: r => React.createElement('b', { style: { color: 'var(--brand-navy)' } }, r.risk_score?.toFixed(1)) },
            { key: 'risk_tier', label: 'Status', align: 'center', render: r => React.createElement(Badge, { tier: toBadgeTier(r.risk_tier) }) },
          ],
          rows: topRiskiest.projects,
        }) : React.createElement('div', { style: { padding: '24px', textAlign: 'center', color: 'var(--text-secondary)' } }, 'Loading...')),
      React.createElement(Card, {
        title: 'Projects by Sector & Ministry',
        action: React.createElement('a', { style: { fontSize: 12, color: 'var(--info-blue)', cursor: 'pointer' }, onClick: () => onNavigate && onNavigate('analytics') }, 'View Details →'),
        style: { flex: 1 },
      },
        React.createElement(SectorMinistryTabs, { sectors, ministries: mapData?.ministries || [] })
      )),

    // Risk Trend + State Map side by side
    React.createElement('div', { style: { display: 'flex', gap: 16 } },
      React.createElement(Card, { title: 'Risk Trend (Portfolio)', style: { flex: 1 } },
        riskTrend?.months?.length > 0 ? React.createElement(LineChart, {
          width: 420,
          height: 200,
          xLabels: (riskTrend.months || []).slice(-7).map(m => m.slice(2)),
          yAxisLabel: '% of portfolio',
          series: [
            { label: 'Cost Overrun Risk', color: 'var(--risk-critical)', points: (riskTrend.cost_overrun_risk_pct || []).slice(-7) },
            { label: 'Time Overrun Risk', color: 'var(--info-blue)', points: (riskTrend.time_overrun_risk_pct || []).slice(-7) },
          ],
        }) : React.createElement('div', { style: { padding: '24px', textAlign: 'center', color: 'var(--text-secondary)' } }, 'Loading...')),
      React.createElement(Card, {
        title: 'Projects by State',
        action: React.createElement('span', { style: { fontSize: 11, color: 'var(--text-muted)' } }, 'Click a state to view its projects'),
        style: { flex: 1.4 },
      },
        // ── map + side panel side-by-side ───────────────────────────────────
        React.createElement('div', { style: { display: 'flex', gap: 16, alignItems: 'flex-start' } },

          // Choropleth — narrowed to leave room for the panel
          React.createElement(IndiaChoropleth, {
            mapData: (mapData?.states || []).map(s => ({ state: s.state, count: s.count })),
            width: 380,
            height: 340,
            onStateClick: (stateName) => onNavigate && onNavigate('projects', { state: stateName }),
          }),

          // ── Special categories panel ──────────────────────────────────────
          mapData && React.createElement('div', {
            style: {
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
              gap: 10,
              paddingTop: 4,
              maxHeight: 340,
              overflowY: 'auto',
              paddingRight: 2,
            }
          },
            // Section label
            React.createElement('div', { style: { fontSize: 10, fontWeight: 700, letterSpacing: '0.06em', color: 'var(--text-muted)', textTransform: 'uppercase' } },
              'Not pinned to a single state'
            ),

            // Multi-state
            mapData.multi_state_count > 0 && React.createElement('div', {
              style: { background: 'var(--bg-page)', borderRadius: 8, padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: 4 }
            },
              React.createElement('div', { style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between' } },
                React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 6 } },
                  React.createElement('div', { style: { width: 20, height: 10, borderRadius: 2, flexShrink: 0, background: 'repeating-linear-gradient(90deg,#5580b8 0 5px,#fff 5px 7px)' } }),
                  React.createElement('span', { style: { fontSize: 12, fontWeight: 600, color: 'var(--text-body)' } }, 'Multi-State')
                ),
                React.createElement('span', { style: { fontSize: 18, fontWeight: 700, color: 'var(--brand-navy)' } }, mapData.multi_state_count)
              ),
              React.createElement('div', { style: { fontSize: 10, color: 'var(--text-muted)', lineHeight: 1.4 } },
                'Split-credited across constituent states on the map'
              )
            ),

            // PAN India / Offshore
            ...(mapData.special_categories || []).map(cat =>
              React.createElement('div', {
                key: cat.label,
                style: { background: 'var(--bg-page)', borderRadius: 8, padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: 4 }
              },
                React.createElement('div', { style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between' } },
                  React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 6 } },
                    React.createElement('div', { style: {
                      width: 20, height: 10, borderRadius: 2, flexShrink: 0,
                      background: cat.label === 'Offshore'
                        ? 'linear-gradient(90deg,#0d2557,#5580b8)'
                        : 'var(--info-teal)',
                    } }),
                    React.createElement('span', { style: { fontSize: 12, fontWeight: 600, color: 'var(--text-body)' } }, cat.label)
                  ),
                  React.createElement('span', { style: { fontSize: 18, fontWeight: 700, color: 'var(--brand-navy)' } }, cat.count)
                ),
                React.createElement('div', { style: { fontSize: 10, color: 'var(--text-muted)', lineHeight: 1.4 } },
                  'No single geographic boundary — not plotted on map'
                )
              )
            ),

            // Legend note
            React.createElement('div', { style: { marginTop: 4, fontSize: 10, color: 'var(--text-disabled)', lineHeight: 1.5 } },
              'Map shows split-credited counts. Hover a state for exact total.'
            )
          )
        )
      )
    ));
}
