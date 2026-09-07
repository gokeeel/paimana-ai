import React, { useState } from 'react';
import { Card } from '../components/ds/core/Card.jsx';
import { Button } from '../components/ds/core/Button.jsx';
import { Select } from '../components/ds/forms/Select.jsx';
import { SearchInput } from '../components/ds/forms/SearchInput.jsx';
import { AlertTypeCard } from '../components/ds/feedback/AlertTypeCard.jsx';
import { Pagination } from '../components/ds/navigation/Pagination.jsx';
import { DonutChart, LineChart } from '../components/charts.jsx';
import { alertsAPI } from '../services/api';
import { useFetch } from '../hooks/useFetch';

// ── Lifecycle Risk Chart ──────────────────────────────────────────────────────
// Stacked horizontal bar: each lifecycle stage split into Green/Amber/Red
function LifecycleRiskChart({ data }) {
  if (!data?.stages?.length) return null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 2 }}>
        Width = total projects in stage. Colour = risk split.
      </div>
      {/* Legend */}
      <div style={{ display: 'flex', gap: 12, marginBottom: 4 }}>
        {[['Green', 'var(--risk-stable)'], ['Amber', 'var(--risk-elevated)'], ['Red', 'var(--risk-critical)']].map(([label, color]) => (
          <span key={label} style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 10, color: 'var(--text-secondary)' }}>
            <span style={{ width: 8, height: 8, borderRadius: 2, background: color, flexShrink: 0 }} />
            {label}
          </span>
        ))}
      </div>
      {(() => {
        const maxTotal = Math.max(...data.stages.map(s => s.total), 1);
        return data.stages.map(s => {
          const barW = (s.total / maxTotal) * 100;
          const gPct = s.total ? (s.green / s.total) * 100 : 0;
          const aPct = s.total ? (s.amber / s.total) * 100 : 0;
          const rPct = s.total ? (s.red   / s.total) * 100 : 0;
          const riskPct = s.total ? Math.round((s.amber + s.red) / s.total * 100) : 0;
          return (
            <div key={s.stage} style={{ display: 'grid', gridTemplateColumns: '130px 1fr 44px', alignItems: 'center', gap: 8 }}>
              <span style={{ fontSize: 10.5, color: 'var(--text-body)', textAlign: 'right' }}>{s.stage}</span>
              <div style={{ height: 18, background: 'var(--border-table)', borderRadius: 3, overflow: 'hidden', width: `${barW}%` }}>
                <div style={{ display: 'flex', height: '100%' }}>
                  <div style={{ width: `${gPct}%`, background: 'var(--risk-stable)' }} />
                  <div style={{ width: `${aPct}%`, background: 'var(--risk-elevated)' }} />
                  <div style={{ width: `${rPct}%`, background: 'var(--risk-critical)' }} />
                </div>
              </div>
              <span style={{ fontSize: 10.5, fontWeight: 700, color: riskPct > 60 ? 'var(--risk-critical)' : riskPct > 30 ? 'var(--risk-elevated)' : 'var(--risk-stable)' }}>
                {riskPct}%
              </span>
            </div>
          );
        });
      })()}
      <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 2 }}>
        % = at-risk share (Amber + Red) within each stage
      </div>
    </div>
  );
}

const ALERT_TYPE_STYLE = {
  'Rapidly Deteriorating': { icon: 'alert-triangle', color: 'var(--risk-critical)', bg: 'var(--risk-critical-bg)' },
  'Newly at Risk': { icon: 'alert-triangle', color: 'var(--risk-elevated)', bg: 'var(--risk-elevated-bg)' },
  'Stalled / Overdue': { icon: 'clock', color: 'var(--info-blue)', bg: 'var(--info-blue-bg)' },
  'High Cost Escalation Risk': { icon: 'bar-chart-2', color: 'var(--info-purple)', bg: 'var(--info-purple-bg)' },
};
const ACTION_COLOR = { Review: 'var(--info-blue)', Prioritise: 'var(--risk-elevated)', Investigate: 'var(--info-purple)', Escalate: 'var(--risk-critical)', Analyse: 'var(--info-teal)' };

export default function Alerts() {
  const [page, setPage] = useState(1);
  const [typeFilter, setTypeFilter] = useState('');
  const [search, setSearch] = useState('');

  const { data: list, loading, error } = useFetch(() => alertsAPI.list(page, 8), [page]);
  const { data: distribution } = useFetch(() => alertsAPI.getDistribution());
  const { data: trend } = useFetch(() => alertsAPI.getTrend());
  const { data: lifecycle } = useFetch(() => alertsAPI.getLifecycleRisk());

  if (error) {
    return <div style={{ padding: 24, textAlign: 'center', color: 'var(--risk-critical)' }}>Error: {error}</div>;
  }

  const summary = list?.summary;
  // NOTE: backend has no server-side type/search filter for alerts — applied client-side, current page only.
  const alerts = (list?.alerts || []).filter(a =>
    (!typeFilter || a.alert_type === typeFilter) &&
    (!search || a.project_name.toLowerCase().includes(search.toLowerCase()) || a.uid.includes(search)),
  );
  const totalPages = list ? Math.ceil(list.total / 8) : 1;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Alerts &gt;</div>
        <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>Alerts</div>
        <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>Early warnings for proactive intervention</div>
      </div>

      {summary && (
        <div style={{ display: 'flex', gap: 16 }}>
          {[
            { key: 'Rapidly Deteriorating', n: summary.rapidly_deteriorating },
            { key: 'Newly at Risk', n: summary.newly_at_risk },
            { key: 'Stalled / Overdue', n: summary.stalled_overdue },
            { key: 'High Cost Escalation Risk', n: summary.high_cost_escalation },
          ].map(s => (
            <div key={s.key} onClick={() => setTypeFilter(typeFilter === s.key ? '' : s.key)} style={{ flex: 1, cursor: 'pointer' }}>
              <AlertTypeCard {...ALERT_TYPE_STYLE[s.key]} count={s.n} label={s.key} />
            </div>
          ))}
        </div>
      )}

      <Card bodyStyle={{ display: 'flex', gap: 12, alignItems: 'flex-end', flexWrap: 'wrap' }}>
        <Select
          label="Alert Type"
          placeholder="All"
          options={Object.keys(ALERT_TYPE_STYLE)}
          value={typeFilter}
          onChange={setTypeFilter}
          width={220}
        />
        <SearchInput placeholder="Search projects, ID, or keyword..." value={search} onChange={setSearch} width={260} />
        <Button variant="secondary" onClick={() => { setTypeFilter(''); setSearch(''); }}>Reset</Button>
      </Card>

      <div style={{ display: 'flex', gap: 16 }}>
        <Card title="Recent Alerts" style={{ flex: 1.7 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: -8, marginBottom: 10 }}>
            Projects requiring attention based on AI predictions and recent changes
          </div>
          {loading ? (
            <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>
          ) : alerts.length === 0 ? (
            <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>No alerts found</div>
          ) : (
            <>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontFamily: 'var(--font-sans)' }}>
                <thead>
                  <tr style={{ background: 'var(--bg-table-header)' }}>
                    {['Project', 'Ministry', 'State', 'Alert Type', 'Risk (Δ)', 'Key Reason', 'Date', 'Action'].map(h => (
                      <th key={h} style={{ fontSize: 10.5, fontWeight: 600, color: 'var(--text-body)', textTransform: 'uppercase', padding: '8px', textAlign: 'left', whiteSpace: 'nowrap' }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {alerts.map(a => {
                    const t = ALERT_TYPE_STYLE[a.alert_type] || { color: 'var(--text-secondary)', bg: '#F5F5F5' };
                    return (
                      <tr key={a.uid} style={{ borderBottom: '1px solid var(--border-table)' }}>
                        <td style={{ padding: 8 }}>
                          <div style={{ color: 'var(--brand-navy)', fontWeight: 500, fontSize: 12 }}>{a.project_name}</div>
                          <div style={{ color: 'var(--text-disabled)', fontSize: 10 }}>{a.uid}</div>
                        </td>
                        <td style={{ padding: 8, fontSize: 11.5, color: 'var(--text-secondary)' }}>{a.ministry}</td>
                        <td style={{ padding: 8, fontSize: 11.5, color: 'var(--text-secondary)' }}>{a.state}</td>
                        <td style={{ padding: 8 }}>
                          <span style={{ fontSize: 10.5, fontWeight: 600, color: t.color, background: t.bg, borderRadius: 4, padding: '3px 8px' }}>{a.alert_type}</span>
                        </td>
                        <td style={{ padding: 8, textAlign: 'center' }}>
                          <div style={{ fontWeight: 700, color: 'var(--brand-navy)', fontSize: 12 }}>{a.risk_score.toFixed(1)}</div>
                          <div style={{ fontSize: 10, color: a.risk_score_delta_1m >= 0 ? 'var(--risk-critical)' : 'var(--risk-stable)' }}>
                            {a.risk_score_delta_1m >= 0 ? '↑' : '↓'}{Math.abs(a.risk_score_delta_1m).toFixed(1)}
                          </div>
                        </td>
                        <td style={{ padding: 8, fontSize: 11, color: 'var(--text-body)', maxWidth: 220 }}>{a.key_reason}</td>
                        <td style={{ padding: 8, fontSize: 11, color: 'var(--text-muted)', textAlign: 'center', whiteSpace: 'nowrap' }}>{a.alert_date}</td>
                        <td style={{ padding: 8, textAlign: 'center' }}>
                          <span style={{ fontSize: 11, fontWeight: 600, color: ACTION_COLOR[a.recommended_action] || 'var(--info-blue)' }}>{a.recommended_action}</span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <div style={{ marginTop: 14 }}>
                <Pagination page={page} totalPages={totalPages} totalRows={list?.total || 0} rowsPerPage={8} onPageChange={setPage} />
              </div>
            </>
          )}
        </Card>

        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 16 }}>
          <Card title="Alert Distribution">
            {distribution?.segments?.length > 0 ? (
              <DonutChart
                centerLabel={distribution.total.toLocaleString('en-IN')}
                centerSub="Total Alerts"
                size={110}
                segments={distribution.segments.map(s => ({
                  label: s.type,
                  value: s.count,
                  color: ALERT_TYPE_STYLE[s.type]?.color || 'var(--text-muted)',
                }))}
              />
            ) : <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>}
          </Card>

          <Card title="Alerts Trend (Last 6 Months)">
            {trend?.months?.length > 0 ? (
              <LineChart
                width={340}
                height={200}
                xLabels={trend.months.slice(-6).map(m => m.slice(2))}
                series={[
                  { label: 'Rapidly Deteriorating', color: 'var(--risk-critical)', points: trend.rapidly_deteriorating.slice(-6) },
                  { label: 'Newly at Risk', color: 'var(--risk-elevated)', points: trend.newly_at_risk.slice(-6) },
                  { label: 'Stalled / Overdue', color: 'var(--info-blue)', points: trend.stalled_overdue.slice(-6) },
                  { label: 'Cost Escalation Risk', color: 'var(--info-purple)', points: trend.high_cost_escalation.slice(-6) },
                ]}
              />
            ) : <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>}
          </Card>

          <Card title="Risk by Project Lifecycle Stage">
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: -8, marginBottom: 10 }}>
              Where in the schedule does risk concentrate? Bar width = project count. % = at-risk share.
            </div>
            <LifecycleRiskChart data={lifecycle} />
          </Card>
        </div>
      </div>
    </div>
  );
}
