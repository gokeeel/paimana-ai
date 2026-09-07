import React from 'react';
import { Card } from '../components/ds/core/Card.jsx';
import { LineChart } from '../components/charts.jsx';
import { analyticsAPI } from '../services/api';
import { useFetch } from '../hooks/useFetch';

// ── Reusable stacked horizontal bar (Green | Amber | Red) ────────────────────
function StackedRiskBar({ green, amber, red, total, showPct = false }) {
  if (!total) return React.createElement('span', { style: { fontSize: 10, color: 'var(--text-disabled)' } }, '—');
  const gP = (green / total) * 100;
  const aP = (amber / total) * 100;
  const rP = (red   / total) * 100;
  const atRiskPct = Math.round((amber + red) / total * 100);
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
      <div style={{ flex: 1, height: 14, borderRadius: 3, overflow: 'hidden', display: 'flex' }}>
        <div style={{ width: `${gP}%`, background: 'var(--risk-stable)' }} />
        <div style={{ width: `${aP}%`, background: 'var(--risk-elevated)' }} />
        <div style={{ width: `${rP}%`, background: 'var(--risk-critical)' }} />
      </div>
      {showPct && (
        <span style={{ fontSize: 10, fontWeight: 700, width: 32, textAlign: 'right',
          color: atRiskPct > 60 ? 'var(--risk-critical)' : atRiskPct > 30 ? 'var(--risk-elevated)' : 'var(--risk-stable)' }}>
          {atRiskPct}%
        </span>
      )}
    </div>
  );
}

// ── Sector Risk heatmap-style table ─────────────────────────────────────────
function SectorRiskTable({ data }) {
  if (!data?.rows?.length) return <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>;
  // show top 10 by red count
  const rows = data.rows.slice(0, 10);
  return (
    <div>
      {/* Legend */}
      <div style={{ display: 'flex', gap: 12, marginBottom: 10 }}>
        {[['Green','var(--risk-stable)'],['Amber','var(--risk-elevated)'],['Red','var(--risk-critical)']].map(([l,c]) => (
          <span key={l} style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 10, color: 'var(--text-secondary)' }}>
            <span style={{ width: 8, height: 8, borderRadius: 2, background: c }} />{l}
          </span>
        ))}
        <span style={{ marginLeft: 'auto', fontSize: 10, color: 'var(--text-muted)' }}>% = at-risk (Amber+Red)</span>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        {rows.map(r => (
          <div key={r.sector} style={{ display: 'grid', gridTemplateColumns: '170px 1fr 38px 38px', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 11, color: 'var(--text-body)', textAlign: 'right', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }} title={r.sector}>{r.sector}</span>
            <StackedRiskBar green={r.green} amber={r.amber} red={r.red} total={r.total} showPct />
            <span style={{ fontSize: 10, color: 'var(--text-muted)', textAlign: 'right' }}>{r.total}</span>
            <span style={{ fontSize: 10, fontWeight: 700, color: 'var(--risk-critical)', textAlign: 'right' }}>{r.red}🔴</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── Progress bucket × risk chart ─────────────────────────────────────────────
function ProgressRiskChart({ data }) {
  if (!data?.rows?.length) return <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>;
  const maxTotal = Math.max(...data.rows.map(r => r.total), 1);
  return (
    <div>
      <div style={{ display: 'flex', gap: 12, marginBottom: 10 }}>
        {[['Green','var(--risk-stable)'],['Amber','var(--risk-elevated)'],['Red','var(--risk-critical)']].map(([l,c]) => (
          <span key={l} style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 10, color: 'var(--text-secondary)' }}>
            <span style={{ width: 8, height: 8, borderRadius: 2, background: c }} />{l}
          </span>
        ))}
        <span style={{ marginLeft: 'auto', fontSize: 10, color: 'var(--text-muted)' }}>Bar width = project count</span>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {data.rows.map(r => (
          <div key={r.bucket} style={{ display: 'grid', gridTemplateColumns: '76px 1fr 36px', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 11, color: 'var(--text-body)', textAlign: 'right' }}>{r.bucket}</span>
            <div style={{ height: 18, background: 'var(--border-table)', borderRadius: 3, overflow: 'hidden' }}>
              <div style={{ width: `${(r.total / maxTotal) * 100}%`, height: '100%', display: 'flex' }}>
                <div style={{ width: r.total ? `${r.green/r.total*100}%` : 0, background: 'var(--risk-stable)' }} />
                <div style={{ width: r.total ? `${r.amber/r.total*100}%` : 0, background: 'var(--risk-elevated)' }} />
                <div style={{ width: r.total ? `${r.red/r.total*100}%`   : 0, background: 'var(--risk-critical)' }} />
              </div>
            </div>
            <span style={{ fontSize: 10, fontWeight: 600, color: 'var(--brand-navy)', textAlign: 'right' }}>{r.total}</span>
          </div>
        ))}
      </div>
      <div style={{ marginTop: 8, fontSize: 10, color: 'var(--text-muted)' }}>
        Insight: near-complete projects (80–100%) carry the highest Red count — cost escalation accumulates late.
      </div>
    </div>
  );
}

// ── Slip probability gauge bars ───────────────────────────────────────────────
function SlipDistributionChart({ data }) {
  if (!data?.buckets?.length) return <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>;
  const total = data.buckets.reduce((s, b) => s + b.count, 0);
  const COLORS = ['var(--risk-stable)', 'var(--info-blue)', 'var(--risk-elevated)', 'var(--risk-critical)'];
  const max = Math.max(...data.buckets.map(b => b.count), 1);
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {data.buckets.map((b, i) => (
        <div key={b.label} style={{ display: 'grid', gridTemplateColumns: '150px 1fr 44px 40px', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 11, color: 'var(--text-body)', textAlign: 'right' }}>{b.label}</span>
          <div style={{ height: 18, background: 'var(--border-table)', borderRadius: 2 }}>
            <div style={{ height: '100%', width: `${(b.count / max) * 100}%`, background: COLORS[i], borderRadius: 2 }} />
          </div>
          <span style={{ fontSize: 11, fontWeight: 700, color: COLORS[i] }}>{b.count}</span>
          <span style={{ fontSize: 10, color: 'var(--text-muted)' }}>{total ? (b.count/total*100).toFixed(0) : 0}%</span>
        </div>
      ))}
      <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 4 }}>
        Insight: {data.buckets[3]?.count || 0} projects have Critical (75–100%) time overrun probability.
      </div>
    </div>
  );
}

// ── Cost overrun depth chart ──────────────────────────────────────────────────
function CostOverrunChart({ data }) {
  if (!data?.rows?.length) return <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>;
  const maxTotal = Math.max(...data.rows.map(r => r.total), 1);
  return (
    <div>
      <div style={{ display: 'flex', gap: 12, marginBottom: 10 }}>
        {[['Green','var(--risk-stable)'],['Amber','var(--risk-elevated)'],['Red','var(--risk-critical)']].map(([l,c]) => (
          <span key={l} style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 10, color: 'var(--text-secondary)' }}>
            <span style={{ width: 8, height: 8, borderRadius: 2, background: c }} />{l}
          </span>
        ))}
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {data.rows.map(r => (
          <div key={r.bucket} style={{ display: 'grid', gridTemplateColumns: '90px 1fr 38px', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 11, color: 'var(--text-body)', textAlign: 'right' }}>{r.bucket}</span>
            <div style={{ height: 18, background: 'var(--border-table)', borderRadius: 3, overflow: 'hidden' }}>
              <div style={{ width: `${(r.total / maxTotal) * 100}%`, height: '100%', display: 'flex' }}>
                <div style={{ width: r.total ? `${r.green/r.total*100}%` : 0, background: 'var(--risk-stable)' }} />
                <div style={{ width: r.total ? `${r.amber/r.total*100}%` : 0, background: 'var(--risk-elevated)' }} />
                <div style={{ width: r.total ? `${r.red/r.total*100}%`   : 0, background: 'var(--risk-critical)' }} />
              </div>
            </div>
            <span style={{ fontSize: 10, fontWeight: 600, color: 'var(--brand-navy)', textAlign: 'right' }}>{r.total}</span>
          </div>
        ))}
      </div>
      <div style={{ marginTop: 8, fontSize: 10, color: 'var(--text-muted)' }}>
        Insight: Even "No overrun" projects carry significant Amber/Red risk — schedule risk drives the model more than cost alone.
      </div>
    </div>
  );
}

// ── Project Status summary bar ────────────────────────────────────────────────
function StatusSummary({ status }) {
  if (!status) return null;
  const items = [
    { label: 'On Track', count: status.on_track.count, pct: status.on_track.pct, color: 'var(--risk-stable)', bg: 'var(--risk-stable-bg)' },
    { label: 'Delayed', count: status.delayed.count, pct: status.delayed.pct, color: 'var(--risk-elevated)', bg: 'var(--risk-elevated-bg)' },
    { label: 'Stalled', count: status.stalled.count, pct: status.stalled.pct, color: 'var(--risk-critical)', bg: 'var(--risk-critical-bg)' },
  ];
  return (
    <div style={{ display: 'flex', gap: 16 }}>
      {items.map(it => (
        <div key={it.label} style={{ flex: 1, background: it.bg, borderRadius: 8, padding: '10px 14px' }}>
          <div style={{ fontSize: 22, fontWeight: 700, color: it.color }}>{it.count.toLocaleString('en-IN')}</div>
          <div style={{ fontSize: 11, color: it.color }}>{it.label}</div>
          <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 2 }}>{it.pct.toFixed(1)}% of portfolio</div>
        </div>
      ))}
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function Analytics() {
  const { data: status }       = useFetch(() => analyticsAPI.getProjectStatus());
  const { data: costTrend }    = useFetch(() => analyticsAPI.getCostProgressTrend());
  const { data: sectorRisk }   = useFetch(() => analyticsAPI.getSectorRisk());
  const { data: progressRisk } = useFetch(() => analyticsAPI.getProgressRisk());
  const { data: slipDist }     = useFetch(() => analyticsAPI.getSlipDistribution());
  const { data: costOverrun }  = useFetch(() => analyticsAPI.getCostOverrunRisk());

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>Analytics</div>
        <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>Deep-dive portfolio breakdowns — risk by sector, progress, slip probability and cost overrun</div>
      </div>

      {/* Project Status */}
      <Card title="Project Status Breakdown">
        <StatusSummary status={status} />
      </Card>

      {/* Row 1: Sector risk + Progress risk */}
      <div style={{ display: 'flex', gap: 16 }}>
        <Card title="Risk by Sector" style={{ flex: 1.1 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: -8, marginBottom: 10 }}>
            Top 10 sectors by Red project count. Width = total projects.
          </div>
          <SectorRiskTable data={sectorRisk} />
        </Card>
        <Card title="Risk by Physical Progress" style={{ flex: 1 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: -8, marginBottom: 10 }}>
            How risk distributes across completion stages.
          </div>
          <ProgressRiskChart data={progressRisk} />
        </Card>
      </div>

      {/* Row 2: Slip distribution + Cost overrun depth */}
      <div style={{ display: 'flex', gap: 16 }}>
        <Card title="Time Overrun Probability Distribution" style={{ flex: 1 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: -8, marginBottom: 10 }}>
            How confident is the model that each project will slip?
          </div>
          <SlipDistributionChart data={slipDist} />
        </Card>
        <Card title="Cost Overrun Depth × Risk Tier" style={{ flex: 1 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: -8, marginBottom: 10 }}>
            Cost revision % buckets coloured by risk tier.
          </div>
          <CostOverrunChart data={costOverrun} />
        </Card>
      </div>

      {/* Row 3: Cost vs Expenditure trend */}
      <Card title="Revised Cost vs. Cumulative Expenditure (₹ Lakh Crore)">
        <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: -8, marginBottom: 10 }}>
          Portfolio-level financial trajectory across all available months.
        </div>
        {costTrend?.months?.length > 0 ? (
          <LineChart
            width={860}
            height={220}
            xLabels={costTrend.months.map(m => m.slice(2))}
            yAxisLabel="₹ Lakh Crore"
            series={[
              { label: 'Revised Cost', color: 'var(--risk-critical)', points: costTrend.revised_cost_lakh_cr, area: true },
              { label: 'Expenditure', color: 'var(--info-blue)', points: costTrend.expenditure_lakh_cr, area: true },
            ]}
          />
        ) : <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>}
      </Card>
    </div>
  );
}
