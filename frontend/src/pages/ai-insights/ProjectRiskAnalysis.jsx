import React, { useState } from 'react';
import { Card } from '../../components/ds/core/Card.jsx';
import { Badge } from '../../components/ds/core/Badge.jsx';
import { Table } from '../../components/ds/data/Table.jsx';
import { Slider } from '../../components/ds/forms/Slider.jsx';
import { Tabs } from '../../components/ds/navigation/Tabs.jsx';
import { Icon } from '../../components/ds/icons/Icon.jsx';
import { Waterfall, LineChart } from '../../components/charts.jsx';
import { projectsAPI, insightsAPI } from '../../services/api';
import { useFetch } from '../../hooks/useFetch';
import { toBadgeTier } from '../../utils/riskTier';
import { realRiskScoreSeries } from '../../utils/history';
import ProjectSearchDropdown from '../../components/ProjectSearchDropdown.jsx';
import { INTEGRATION_DOMAINS } from '../../data/integrationDomains';

export default function ProjectRiskAnalysis({ onNavigate }) {
  const [selectedUid, setSelectedUid] = useState(null);
  const [selectedProject, setSelectedProject] = useState(null);
  const [shapTab, setShapTab] = useState('Time Overrun');
  const [pace, setPace] = useState(0);
  const [land, setLand] = useState(0);
  const [cost, setCost] = useState(0);
  const [quickResult, setQuickResult] = useState(null);

  const { data: detail } = useFetch(() => (selectedUid ? projectsAPI.getDetail(selectedUid) : Promise.resolve(null)), [selectedUid]);
  const { data: history } = useFetch(() => (selectedUid ? projectsAPI.getHistory(selectedUid) : Promise.resolve(null)), [selectedUid]);
  const { data: similar } = useFetch(() => (selectedUid ? insightsAPI.getSimilarProjects(selectedUid, 5) : Promise.resolve(null)), [selectedUid]);
  const { data: shapGlobal } = useFetch(() => insightsAPI.getShapGlobal());
  const { data: prospective } = useFetch(() => (selectedUid ? insightsAPI.getProspectiveRisk(selectedUid) : Promise.resolve(null)), [selectedUid]);

  function handleSelect(p) {
    setSelectedProject(p);
    setSelectedUid(p.uid);
    setQuickResult(null);
  }

  if (!selectedUid) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        <div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>AI Insights</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>Project Risk Analysis</div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>Understand risk drivers and model intelligence for a selected project</div>
        </div>
        <Card>
          <div style={{ fontSize: 14, fontWeight: 600, color: 'var(--brand-navy)', marginBottom: 12 }}>Select a Project to Analyse</div>
          <ProjectSearchDropdown onSelect={handleSelect} width={520} />
          <div style={{ marginTop: 24, display: 'flex', flexDirection: 'column', gap: 8, color: 'var(--text-muted)', fontSize: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--risk-critical)', flexShrink: 0 }} />
              Red risk projects — high probability of cost or time overrun
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--risk-elevated)', flexShrink: 0 }} />
              Amber risk projects — moderate concern, needs monitoring
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--risk-stable)', flexShrink: 0 }} />
              Green risk projects — on track
            </div>
          </div>
        </Card>
      </div>
    );
  }

  if (!detail) {
    return <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>;
  }

  const shapData = (detail.key_risk_drivers || []).map(d => ({ label: d.label, value: d.shap_value }));

  const runQuickWhatIf = async () => {
    const r = await insightsAPI.whatIf(selectedUid, {
      increase_execution_pace_pct: pace,
      improve_land_acquisition_pct: land,
      reduce_cost_escalation_pct: cost,
    });
    setQuickResult(r);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>AI Insights</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>Project Risk Analysis</div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>Understand risk drivers and model intelligence for a selected project</div>
        </div>
        <ProjectSearchDropdown
          onSelect={handleSelect}
          selectedProject={selectedProject}
          placeholder="Change project…"
          width={300}
        />
      </div>

      <Card style={{ background: 'var(--bg-page)', boxShadow: 'none' }} bodyStyle={{ display: 'flex', gap: 24, alignItems: 'center' }}>
        <div style={{ width: 200, flexShrink: 0 }}>
          <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>Selected Project</div>
          <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--brand-navy)' }}>{detail.project_name}</div>
          <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{detail.ministry} | {detail.state}</div>
          <Badge tier={toBadgeTier(detail.risk_tier)} style={{ marginTop: 6 }} />
        </div>
        {[
          { icon: 'alert-triangle', color: 'var(--risk-critical)', v: `${detail.risk_score.toFixed(1)} / 100`, l: 'Risk Score', sub: `${detail.risk_tier} Risk · ${detail.risk_score_delta_1m >= 0 ? '↑' : '↓'} ${Math.abs(detail.risk_score_delta_1m).toFixed(1)} vs last month` },
          { icon: 'clock', color: 'var(--info-blue)', v: `${(detail.slip_prob * 100).toFixed(0)}%`, l: 'Time Overrun Probability' },
          { icon: 'trending-up', color: 'var(--risk-elevated)', v: `${(detail.cost_prob * 100).toFixed(0)}%`, l: 'Cost Escalation Probability' },
          { icon: 'calendar', color: 'var(--info-purple)', v: `${detail.slip_months_pred} months`, l: 'Expected Additional Delay' },
        ].map(m => (
          <div key={m.l} style={{ flex: 1 }}>
            <div style={{ fontSize: 20, fontWeight: 700, color: m.color }}>{m.v}</div>
            <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{m.l}</div>
            {m.sub && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 4, marginTop: 2 }}>
                <Icon name={m.icon} size={12} color={m.color} />
                <span style={{ fontSize: 10, color: m.color }}>{m.sub}</span>
              </div>
            )}
          </div>
        ))}
      </Card>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.4fr', gap: 16 }}>
        <Card title="Prospective Schedule Risk (6-Month, Model-Based)">
          <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 10 }}>
            model1_schedule_risk_6m's own forecast — probability this project crosses its
            original schedule within the next 6 months, from current execution features.
            Independent of the legacy What-If heuristic below.
          </div>
          {!prospective ? (
            <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Loading…</div>
          ) : !prospective.applicable ? (
            <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{prospective.note}</div>
          ) : (
            <div style={{ display: 'flex', alignItems: 'baseline', gap: 8 }}>
              <span style={{ fontSize: 28, fontWeight: 700, color: prospective.probability_6m >= 0.5 ? 'var(--risk-critical)' : 'var(--risk-stable)' }}>
                {(prospective.probability_6m * 100).toFixed(1)}%
              </span>
              <span style={{ fontSize: 11, color: 'var(--text-secondary)' }}>chance of crossing schedule within 6 months</span>
            </div>
          )}
        </Card>

        <Card title="Data Integration Status">
          <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 10 }}>
            Which PAIMANA-CRIP data domains feed this analysis today vs. what's still pending
            integration — shown here rather than left unstated (PRD §12.1).
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px 14px' }}>
            {INTEGRATION_DOMAINS.map(d => (
              <div key={d.label} style={{ display: 'flex', alignItems: 'center', gap: 6 }} title={d.detail}>
                <Badge
                  tier={d.status === 'available' ? 'low' : 'info'}
                  label={d.status === 'available' ? 'Available' : 'Planned'}
                  style={{ fontSize: 9.5, padding: '2px 7px' }}
                />
                <span style={{ fontSize: 11, color: 'var(--text-body)' }}>{d.label}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 16 }}>
        <Card title="Key Risk Drivers (SHAP)">
          <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 8 }}>Top contributing factors for this project (per-project SHAP magnitude)</div>
          {shapData.length > 0 ? <Waterfall data={shapData} /> : <div style={{ color: 'var(--text-secondary)', fontSize: 12 }}>No SHAP data for this project.</div>}
        </Card>

        <Card title="Risk Score History">
          {(() => {
            const { months, scores } = realRiskScoreSeries(history);
            return months.length > 1 ? (
              <LineChart
                width={300}
                xLabels={months.slice(-7).map(m => m.slice(2))}
                yMax={100}
                series={[{ label: 'Risk Score', color: 'var(--brand-navy)', points: scores.slice(-7) }]}
              />
            ) : (
              <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Only one snapshot month has a computed risk score for this project — no trend to show yet.</div>
            );
          })()}
        </Card>

        <Card title="What-If Simulator (Quick)">
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 10 }}>Adjust key factors to see impact on risk and delay</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <Slider label="Increase execution pace" value={pace} valueLabel={`+${pace}%`} min={0} max={100} onChange={setPace} />
            <Slider label="Improve land acquisition progress" value={land} valueLabel={`+${land}%`} min={0} max={100} onChange={setLand} fillColor="var(--risk-stable)" />
            <Slider label="Reduce cost escalation rate" value={cost} valueLabel={`+${cost}%`} min={0} max={100} onChange={setCost} fillColor="var(--risk-elevated)" />
          </div>
          <button
            onClick={runQuickWhatIf}
            style={{ marginTop: 12, width: '100%', padding: '8px 0', background: 'var(--brand-navy)', color: '#fff', border: 'none', borderRadius: 6, fontSize: 12, fontWeight: 600, cursor: 'pointer' }}
          >
            Run Simulation
          </button>
          {quickResult && (
            <div style={{ marginTop: 16, display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div>
                <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>Projected Risk Score</div>
                <div style={{ fontSize: 18, fontWeight: 700 }}>
                  <span style={{ color: 'var(--brand-navy)' }}>{quickResult.original_risk_score.toFixed(1)}</span> →{' '}
                  <span style={{ color: 'var(--risk-stable)' }}>{quickResult.projected_risk_score.toFixed(1)}</span>
                </div>
              </div>
              <div>
                <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>Expected Delay</div>
                <div style={{ fontSize: 18, fontWeight: 700 }}>
                  <span style={{ color: 'var(--brand-navy)' }}>{quickResult.original_delay_months}</span> →{' '}
                  <span style={{ color: 'var(--risk-stable)' }}>{quickResult.projected_delay_months} months</span>
                </div>
              </div>
              <a style={{ fontSize: 11, color: 'var(--info-blue)', cursor: 'pointer' }} onClick={() => onNavigate && onNavigate('what-if')}>Open full What-If Simulator →</a>
            </div>
          )}
        </Card>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 16 }}>
        <Card title="Similar Projects (Risk Benchmarking)">
          <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 8 }}>Same sector, ranked by risk score — a naive benchmark, not a learned similarity model</div>
          {similar?.projects?.length > 0 ? (
            <Table
              columns={[
                { key: 'project_name', label: 'Project' },
                { key: 'state', label: 'State' },
                { key: 'risk_score', label: 'Risk', align: 'center', render: r => r.risk_score.toFixed(1) },
                { key: 'risk_tier', label: 'Status', align: 'center', render: r => <Badge tier={toBadgeTier(r.risk_tier)} /> },
              ]}
              rows={similar.projects}
            />
          ) : <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>No comparable projects found.</div>}
        </Card>

        <Card title="Global Risk Factors (SHAP)">
          {/* Tab switcher */}
          <div style={{ display: 'flex', gap: 0, marginBottom: 10, borderBottom: '1px solid var(--border-light)' }}>
            {['Time Overrun', 'Cost Escalation'].map(tab => (
              <div
                key={tab}
                onClick={() => setShapTab(tab)}
                style={{
                  padding: '6px 14px', fontSize: 11.5, cursor: 'pointer', fontWeight: shapTab === tab ? 600 : 400,
                  color: shapTab === tab ? 'var(--brand-navy)' : 'var(--text-secondary)',
                  borderBottom: shapTab === tab ? '2px solid var(--brand-navy)' : '2px solid transparent',
                  marginBottom: -1,
                }}
              >
                {tab}
              </div>
            ))}
            {shapGlobal?.cuf_signal_pct != null && (
              <span style={{ marginLeft: 'auto', fontSize: 10, color: 'var(--text-muted)', alignSelf: 'center', paddingRight: 4 }}>
                {shapGlobal.cuf_signal_pct}% from raw CUF fields
              </span>
            )}
          </div>
          {(() => {
            const features = shapTab === 'Time Overrun'
              ? (shapGlobal?.time_model || [])
              : (shapGlobal?.cost_model || []);
            if (!features.length) return <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Loading...</div>;
            const maxVal = Math.max(...features.map(f => f.mean_abs_shap));
            return (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 7 }}>
                {features.map(f => (
                  <div key={f.feature} style={{ display: 'grid', gridTemplateColumns: '140px 1fr 46px', alignItems: 'center', gap: 8 }}>
                    <span style={{ fontSize: 10.5, color: 'var(--text-body)', textAlign: 'right', lineHeight: 1.3 }} title={f.feature}>
                      {f.label}
                    </span>
                    <div style={{ height: 16, background: 'var(--border-table)', borderRadius: 2 }}>
                      <div style={{
                        height: '100%',
                        width: `${(f.mean_abs_shap / maxVal) * 100}%`,
                        background: f.source === 'engineered' ? 'var(--info-purple)' : 'var(--sector-bar-gradient)',
                        borderRadius: 2,
                      }} />
                    </div>
                    <span style={{ fontSize: 10.5, fontWeight: 600, color: 'var(--brand-navy)' }}>
                      {f.mean_abs_shap.toFixed(3)}
                    </span>
                  </div>
                ))}
                <div style={{ display: 'flex', gap: 12, marginTop: 6 }}>
                  {[
                    { color: 'var(--sector-bar-gradient)', label: 'Raw CUF field' },
                    { color: 'var(--info-purple)', label: 'Engineered feature' },
                  ].map(l => (
                    <span key={l.label} style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 9.5, color: 'var(--text-secondary)' }}>
                      <span style={{ width: 8, height: 8, background: l.color, borderRadius: 2, flexShrink: 0 }} />
                      {l.label}
                    </span>
                  ))}
                </div>
              </div>
            );
          })()}
        </Card>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <Card style={{ background: 'var(--info-insight-bg)', boxShadow: 'var(--shadow-card)' }}>
            <Icon name="lightbulb" size={18} color="#FBC02D" />
            <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--brand-navy)', margin: '6px 0' }}>Project Status</div>
            <div style={{ fontSize: 12, color: 'var(--text-body)', lineHeight: 1.5 }}>
              This project is currently <b>{detail.status}</b>, with physical progress at <b>{detail.physical_progress.toFixed(0)}%</b> against an elapsed time ratio of <b>{(detail.elapsed_ratio * 100).toFixed(0)}%</b> of the planned schedule.
            </div>
          </Card>
          <Card title="Recommended Actions">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {(detail.key_risk_drivers || []).slice(0, 3).map((d, i) => (
                <div key={d.feature} style={{ display: 'flex', gap: 8, alignItems: 'flex-start' }}>
                  <span style={{ width: 18, height: 18, borderRadius: '50%', background: 'var(--brand-navy)', color: '#fff', fontSize: 10, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>{i + 1}</span>
                  <span style={{ fontSize: 12, color: 'var(--text-body)' }}>Address: {d.label}</span>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
