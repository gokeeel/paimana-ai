import React, { useState } from 'react';
import { Card } from '../../components/ds/core/Card.jsx';
import { Badge } from '../../components/ds/core/Badge.jsx';
import { Icon } from '../../components/ds/icons/Icon.jsx';
import { useFetch } from '../../hooks/useFetch';
import { toBadgeTier } from '../../utils/riskTier';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// ── Donut-style ring for archetype share ──────────────────────────────────────
function RiskRing({ score, color }) {
  const r = 28;
  const circ = 2 * Math.PI * r;
  const offset = circ - (score / 100) * circ;
  return (
    <svg width={70} height={70} viewBox="0 0 70 70">
      <circle cx={35} cy={35} r={r} fill="none" stroke="#e8edf7" strokeWidth={7} />
      <circle
        cx={35} cy={35} r={r} fill="none"
        stroke={color} strokeWidth={7}
        strokeDasharray={circ} strokeDashoffset={offset}
        strokeLinecap="round"
        transform="rotate(-90 35 35)"
        style={{ transition: 'stroke-dashoffset 0.6s ease' }}
      />
      <text x={35} y={40} textAnchor="middle" fontSize={14} fontWeight={700} fill={color}>
        {score.toFixed(0)}
      </text>
    </svg>
  );
}

// ── Archetype card ─────────────────────────────────────────────────────────────
function ArchetypeCard({ a, selected, onClick }) {
  return (
    <div
      onClick={onClick}
      style={{
        background: selected ? a.color : '#fff',
        border: `2px solid ${selected ? a.color : '#e2e8f0'}`,
        borderRadius: 14, padding: 18, cursor: 'pointer',
        transition: 'all 0.18s ease',
        boxShadow: selected ? `0 4px 20px ${a.color}33` : '0 1px 4px rgba(0,0,0,0.06)',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div style={{
          width: 40, height: 40, borderRadius: 10,
          background: selected ? 'rgba(255,255,255,0.2)' : `${a.color}18`,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <Icon name={a.icon} size={20} color={selected ? '#fff' : a.color} />
        </div>
        <RiskRing score={a.avg_risk_score} color={selected ? '#fff' : a.color} />
      </div>

      <div style={{ marginTop: 12 }}>
        <div style={{ fontSize: 13.5, fontWeight: 700, color: selected ? '#fff' : 'var(--brand-navy)', lineHeight: 1.3 }}>
          {a.short_label}
        </div>
        <div style={{ fontSize: 11, color: selected ? 'rgba(255,255,255,0.75)' : 'var(--text-muted)', marginTop: 3 }}>
          {a.n_projects} projects · Avg risk {a.avg_risk_score.toFixed(1)}/100
        </div>
      </div>

      <div style={{
        marginTop: 10, height: 4, borderRadius: 2,
        background: selected ? 'rgba(255,255,255,0.25)' : '#e8edf7',
      }}>
        <div style={{
          height: '100%', borderRadius: 2,
          width: `${a.avg_risk_score}%`,
          background: selected ? 'rgba(255,255,255,0.7)' : a.color,
          transition: 'width 0.5s ease',
        }} />
      </div>
    </div>
  );
}

// ── Project row in detail panel ────────────────────────────────────────────────
function ProjectRow({ p, color }) {
  return (
    <div style={{
      display: 'grid', gridTemplateColumns: '1fr 60px',
      alignItems: 'center', gap: 8,
      padding: '7px 0', borderBottom: '1px solid var(--border-table)',
    }}>
      <div>
        <div style={{ fontSize: 11.5, fontWeight: 500, color: 'var(--brand-navy)', lineHeight: 1.3 }}>{p.project_name}</div>
      </div>
      <div style={{ textAlign: 'right' }}>
        <span style={{ fontSize: 12, fontWeight: 700, color }}>{p.risk_score.toFixed(1)}</span>
      </div>
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function RiskArchetypes({ onBack }) {
  const [selected, setSelected] = useState(null);

  const { data, loading, error } = useFetch(() =>
    fetch(`${API_BASE}/api/archetypes`).then(r => r.json())
  );

  if (loading) {
    return (
      <div style={{ padding: 40, textAlign: 'center', color: 'var(--text-secondary)' }}>
        <Icon name="loader" size={24} color="var(--brand-navy)" />
        <div style={{ marginTop: 8 }}>Loading archetypes…</div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div style={{ padding: 40, textAlign: 'center', color: 'var(--risk-critical)' }}>
        Could not load archetype data. {String(error)}
      </div>
    );
  }

  const { summary, projects } = data;
  const selectedArchetype = selected !== null ? summary.find(a => a.archetype_id === selected) : null;
  const filteredProjects = selected !== null
    ? projects.filter(p => p.archetype_id === selected).sort((a, b) => b.risk_score - a.risk_score)
    : [];

  const totalProjects = summary.reduce((s, a) => s + a.n_projects, 0);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>

      {/* Page header */}
      <div>
        <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
          <a style={{ color: 'var(--info-blue)', cursor: 'pointer' }} onClick={onBack}>AI Insights</a>
          {' '}&gt; Risk Archetypes
        </div>
        <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>Risk Archetypes</div>
        <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>
          Projects clustered by dominant risk pattern using SHAP-based feature grouping · {totalProjects} projects across {summary.length} archetypes
        </div>
      </div>

      {/* How it works banner */}
      <div style={{
        background: 'var(--info-blue-bg)', border: '1px solid var(--info-blue)',
        borderRadius: 10, padding: '10px 16px',
        display: 'flex', gap: 10, alignItems: 'flex-start',
      }}>
        <Icon name="info" size={16} color="var(--info-blue)" style={{ marginTop: 1, flexShrink: 0 }} />
        <div style={{ fontSize: 12, color: 'var(--brand-navy)', lineHeight: 1.55 }}>
          <strong>How archetypes work:</strong> Each project's top SHAP risk drivers are extracted. Projects sharing the same dominant 3-driver combination are grouped into an archetype.
          This reveals <em>why</em> projects are at risk — not just their score — enabling pattern-based interventions rather than project-by-project triage.
        </div>
      </div>

      <div style={{ display: 'flex', gap: 16, alignItems: 'flex-start' }}>

        {/* Left: archetype cards grid */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(2, 1fr)',
            gap: 12,
          }}>
            {summary.map(a => (
              <ArchetypeCard
                key={a.archetype_id}
                a={a}
                selected={selected === a.archetype_id}
                onClick={() => setSelected(selected === a.archetype_id ? null : a.archetype_id)}
              />
            ))}
          </div>

          {/* Portfolio share bar */}
          <Card title="Portfolio Distribution by Archetype">
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 12 }}>
              Share of tracked projects in each risk archetype
            </div>
            {summary.map(a => (
              <div key={a.archetype_id} style={{
                display: 'grid', gridTemplateColumns: '180px 1fr 50px 50px',
                alignItems: 'center', gap: 10, marginBottom: 8,
              }}>
                <span style={{ fontSize: 11, color: 'var(--text-body)', textAlign: 'right', fontWeight: 500 }}>{a.short_label}</span>
                <div style={{ height: 16, background: 'var(--border-table)', borderRadius: 3 }}>
                  <div style={{
                    height: '100%', borderRadius: 3,
                    width: `${(a.n_projects / totalProjects) * 100}%`,
                    background: a.color, transition: 'width 0.5s',
                  }} />
                </div>
                <span style={{ fontSize: 11, fontWeight: 700, color: a.color, textAlign: 'right' }}>{a.n_projects}</span>
                <span style={{ fontSize: 10, color: 'var(--text-muted)', textAlign: 'right' }}>
                  {((a.n_projects / totalProjects) * 100).toFixed(0)}%
                </span>
              </div>
            ))}
          </Card>
        </div>

        {/* Right: detail panel */}
        <div style={{ width: 360, flexShrink: 0, display: 'flex', flexDirection: 'column', gap: 12 }}>
          {!selectedArchetype ? (
            <Card style={{ textAlign: 'center', padding: '32px 20px' }}>
              <Icon name="mouse-pointer-click" size={32} color="var(--text-muted)" />
              <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--brand-navy)', marginTop: 12 }}>
                Select an archetype
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 6, lineHeight: 1.5 }}>
                Click any archetype card on the left to see its description and the projects within that risk pattern.
              </div>
            </Card>
          ) : (
            <>
              {/* Archetype description card */}
              <Card style={{
                borderLeft: `4px solid ${selectedArchetype.color}`,
                background: `${selectedArchetype.color}08`,
              }}>
                <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                  <div style={{
                    width: 38, height: 38, borderRadius: 9, flexShrink: 0,
                    background: `${selectedArchetype.color}20`,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                  }}>
                    <Icon name={selectedArchetype.icon} size={18} color={selectedArchetype.color} />
                  </div>
                  <div>
                    <div style={{ fontSize: 15, fontWeight: 700, color: 'var(--brand-navy)' }}>
                      {selectedArchetype.short_label}
                    </div>
                    <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 2 }}>
                      {selectedArchetype.n_projects} projects · Avg risk score {selectedArchetype.avg_risk_score}/100
                    </div>
                  </div>
                </div>
                <div style={{ fontSize: 12, color: 'var(--text-body)', lineHeight: 1.6, marginTop: 12 }}>
                  {selectedArchetype.description}
                </div>

                {/* Key drivers */}
                <div style={{ marginTop: 12 }}>
                  <div style={{ fontSize: 10, fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 6 }}>
                    Dominant risk drivers
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                    {selectedArchetype.label.split('+').map((d, i) => (
                      <div key={i} style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                        <span style={{
                          width: 18, height: 18, borderRadius: '50%', flexShrink: 0,
                          background: selectedArchetype.color, color: '#fff',
                          fontSize: 10, fontWeight: 700,
                          display: 'flex', alignItems: 'center', justifyContent: 'center',
                        }}>{i + 1}</span>
                        <span style={{ fontSize: 11.5, color: 'var(--text-body)' }}>{d.trim()}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Recommended intervention */}
                <div style={{
                  marginTop: 12, background: 'rgba(255,255,255,0.7)',
                  borderRadius: 8, padding: '8px 12px',
                }}>
                  <div style={{ fontSize: 10, fontWeight: 700, color: selectedArchetype.color, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                    Recommended action
                  </div>
                  <div style={{ fontSize: 12, color: 'var(--text-body)', marginTop: 4, lineHeight: 1.5 }}>
                    {selectedArchetype.archetype_id === 0 && 'Conduct joint review with implementing agency. Escalate persistent cost revision cases to ministry.'}
                    {selectedArchetype.archetype_id === 1 && 'Request expenditure vs. physical milestone reconciliation. Flag for IPMD inspection if gap persists.'}
                    {selectedArchetype.archetype_id === 2 && 'Issue formal deadline extension notice. Assess causes of slippage — contractor capacity, land issues, approvals.'}
                    {selectedArchetype.archetype_id === 3 && 'Initiate preventive monitoring. Identify bottlenecks before they escalate to Red tier.'}
                  </div>
                </div>
              </Card>

              {/* Projects in this archetype */}
              <Card title={`Projects in this archetype (${filteredProjects.length})`}>
                <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 8 }}>
                  Sorted by risk score descending
                </div>
                <div style={{ maxHeight: 340, overflowY: 'auto' }}>
                  {filteredProjects.slice(0, 30).map(p => (
                    <ProjectRow key={p.uid} p={p} color={selectedArchetype.color} />
                  ))}
                  {filteredProjects.length > 30 && (
                    <div style={{ fontSize: 11, color: 'var(--text-muted)', textAlign: 'center', padding: '8px 0' }}>
                      … and {filteredProjects.length - 30} more projects
                    </div>
                  )}
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
