import React, { useState } from 'react';
import { Card } from '../../components/ds/core/Card.jsx';
import { Badge } from '../../components/ds/core/Badge.jsx';
import { Button } from '../../components/ds/core/Button.jsx';
import { Slider } from '../../components/ds/forms/Slider.jsx';
import { Icon } from '../../components/ds/icons/Icon.jsx';
import { LineChart } from '../../components/charts.jsx';
import { projectsAPI, insightsAPI } from '../../services/api';
import { useFetch } from '../../hooks/useFetch';
import { toBadgeTier } from '../../utils/riskTier';
import { realRiskScoreSeries } from '../../utils/history';
import ProjectSearchDropdown from '../../components/ProjectSearchDropdown.jsx';

export default function WhatIfSimulatorPage({ onBack }) {
  const [selectedUid, setSelectedUid] = useState(null);
  const [selectedProject, setSelectedProject] = useState(null);
  const [pace, setPace] = useState(0);
  const [land, setLand] = useState(0);
  const [cost, setCost] = useState(0);
  const [result, setResult] = useState(null);
  const [v2Result, setV2Result] = useState(null);
  const [running, setRunning] = useState(false);

  const { data: detail } = useFetch(() => (selectedUid ? projectsAPI.getDetail(selectedUid) : Promise.resolve(null)), [selectedUid]);
  const { data: history } = useFetch(() => (selectedUid ? projectsAPI.getHistory(selectedUid) : Promise.resolve(null)), [selectedUid]);

  function handleSelect(p) {
    setSelectedProject(p);
    setSelectedUid(p.uid);
    setPace(0); setLand(0); setCost(0); setResult(null);
  }

  const reset = () => { setPace(0); setLand(0); setCost(0); setResult(null); setV2Result(null); };

  const runSimulation = async () => {
    setRunning(true);
    const adjustments = {
      increase_execution_pace_pct: pace,
      improve_land_acquisition_pct: land,
      reduce_cost_escalation_pct: cost,
    };
    try {
      const [r, r2] = await Promise.all([
        insightsAPI.whatIf(selectedUid, adjustments),
        insightsAPI.whatIfV2(selectedUid, adjustments).catch(() => null),
      ]);
      setResult(r);
      setV2Result(r2);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
            <a style={{ color: 'var(--info-blue)', cursor: 'pointer' }} onClick={onBack}>AI Insights</a> &gt; What-If Simulator
          </div>
          <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>What-If Simulator</div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>Explore how changes in key project factors can impact risk and delay outcomes</div>
        </div>
      </div>

      <Card title="1. Select a Project">
        <ProjectSearchDropdown
          onSelect={handleSelect}
          selectedProject={selectedProject}
          placeholder="Search by name or UID…"
          width={480}
        />
      </Card>

      {detail && (
        <Card bodyStyle={{ display: 'flex', gap: 20, alignItems: 'center' }}>
          <div style={{ width: 210, flexShrink: 0 }}>
            <div style={{ fontSize: 10, color: 'var(--text-disabled)' }}>Selected Project</div>
            <div style={{ fontSize: 17, fontWeight: 700, color: 'var(--brand-navy)' }}>{detail.project_name}</div>
            <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{detail.ministry} | {detail.state}</div>
            <Badge tier={toBadgeTier(detail.risk_tier)} style={{ marginTop: 6 }} />
          </div>
          {[
            { icon: 'alert-triangle', color: 'var(--risk-critical)', v: `${detail.risk_score.toFixed(1)} / 100`, l: 'Current Risk Score', sub: detail.risk_tier },
            { icon: 'clock', color: 'var(--info-blue)', v: `${detail.slip_months_pred} months`, l: 'Predicted Delay' },
            { icon: 'coins', color: 'var(--info-purple)', v: `${(detail.cost_prob * 100).toFixed(0)}%`, l: 'Cost Escalation Probability' },
            { icon: 'circle', color: 'var(--risk-elevated-strong)', v: detail.status, l: 'Current Status', sub: `${detail.physical_progress.toFixed(0)}% progress` },
          ].map(m => (
            <div key={m.l} style={{ flex: 1 }}>
              <Icon name={m.icon} size={18} color={m.color} />
              <div style={{ fontSize: 20, fontWeight: 700, color: m.color, marginTop: 4 }}>{m.v}</div>
              <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{m.l}</div>
              {m.sub && <div style={{ fontSize: 10, color: m.color }}>{m.sub}</div>}
            </div>
          ))}
        </Card>
      )}

      {detail && (
        <div style={{ display: 'flex', gap: 16 }}>
          <Card style={{ flex: 0.75 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 4 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <Icon name="sliders-horizontal" size={16} color="var(--brand-navy)" />
                <span style={{ fontSize: 15, fontWeight: 700, color: 'var(--brand-navy)' }}>Adjust Project Factors</span>
              </div>
              <Button variant="secondary" size="sm" onClick={reset}>Reset</Button>
            </div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 14 }}>Modify key parameters to see how they influence risk and delay</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <Slider label="Increase execution pace" value={pace} valueLabel={`+${pace}%`} min={0} max={100} onChange={setPace} />
              <Slider label="Improve land acquisition progress" value={land} valueLabel={`+${land}%`} min={0} max={100} onChange={setLand} fillColor="var(--risk-stable)" />
              <Slider label="Reduce cost escalation rate" value={cost} valueLabel={`+${cost}%`} min={0} max={100} onChange={setCost} fillColor="var(--risk-elevated)" />
            </div>
            <Button variant="primary" onClick={runSimulation} disabled={running} full style={{ marginTop: 16 }}>
              {running ? 'Simulating...' : 'Run Simulation'}
            </Button>
          </Card>

          <Card style={{ flex: 1.25 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
              <Icon name="bar-chart-2" size={16} color="var(--brand-navy)" />
              <span style={{ fontSize: 15, fontWeight: 700, color: 'var(--brand-navy)' }}>Projected Outcome</span>
              <Badge tier="info" label="Heuristic" style={{ fontSize: 9, padding: '2px 7px' }} />
            </div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 10 }}>Fixed point-reduction on the output score — a UI approximation, not a model re-run. See "Model-Based Re-Run" below for the validated version.</div>
            {!result ? (
              <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)', fontSize: 12 }}>Adjust factors and click "Run Simulation" to see projected outcome.</div>
            ) : (
              <>
                <div style={{ display: 'flex', gap: 10 }}>
                  {[
                    { bg: 'var(--risk-critical-bg)', icon: 'alert-triangle', color: 'var(--risk-critical)', label: 'Risk Score', a: result.original_risk_score.toFixed(1), b: result.projected_risk_score.toFixed(1), delta: result.delta },
                    { bg: 'var(--info-blue-bg)', icon: 'clock', color: 'var(--info-blue)', label: 'Expected Delay', a: `${result.original_delay_months} mo`, b: `${result.projected_delay_months} mo`, delta: result.delay_delta },
                  ].map(b => (
                    <div key={b.label} style={{ flex: 1, background: b.bg, borderRadius: 8, padding: 12 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                        <Icon name={b.icon} size={13} color={b.color} />
                        <span style={{ fontSize: 11.5, fontWeight: 600, color: b.color }}>{b.label}</span>
                      </div>
                      <div style={{ fontSize: 19, fontWeight: 700, color: 'var(--text-body)', marginTop: 6 }}>{b.a} → {b.b}</div>
                      <div style={{ fontSize: 12, fontWeight: 700, color: b.delta <= 0 ? 'var(--risk-stable)' : 'var(--risk-critical)', marginTop: 2 }}>
                        {b.delta <= 0 ? '↓' : '↑'} {Math.abs(b.delta).toFixed(1)}
                      </div>
                    </div>
                  ))}
                </div>
                <div style={{ marginTop: 12, background: result.delta <= 0 ? 'var(--risk-stable-bg)' : 'var(--risk-critical-bg)', borderLeft: `3px solid ${result.delta <= 0 ? 'var(--risk-stable)' : 'var(--risk-critical)'}`, borderRadius: 8, padding: '12px 16px' }}>
                  <div style={{ fontSize: 12.5, fontWeight: 700, color: result.delta <= 0 ? 'var(--risk-stable)' : 'var(--risk-critical)' }}>
                    {result.delta <= 0 ? 'Improvement Scenario' : 'Worsening Scenario'}
                  </div>
                  <div style={{ fontSize: 11.5, color: 'var(--text-body)', marginTop: 3 }}>
                    Risk score moves from <b>{result.original_risk_score.toFixed(1)}</b> to <b>{result.projected_risk_score.toFixed(1)}</b>, with a
                    change of <b>{Math.abs(result.delay_delta)} months</b> in expected delay.
                  </div>
                </div>
              </>
            )}
          </Card>
        </div>
      )}

      {detail && result && (
        <Card>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
            <Icon name="cpu" size={16} color="var(--brand-navy)" />
            <span style={{ fontSize: 15, fontWeight: 700, color: 'var(--brand-navy)' }}>Model-Based Re-Run</span>
            <Badge tier="low" label="model1_schedule_risk_6m" style={{ fontSize: 9, padding: '2px 7px' }} />
          </div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 10 }}>
            Adjustments are applied to real features (physical progress, execution velocity,
            cost revision) and re-run through the trained schedule-risk classifier — this is a
            model-based scenario, not proof of causality.
          </div>
          {!v2Result ? (
            <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Model-based re-run unavailable.</div>
          ) : (
            <>
              <div style={{ display: 'flex', gap: 10 }}>
                <div style={{ flex: 1, background: 'var(--risk-critical-bg)', borderRadius: 8, padding: 12 }}>
                  <div style={{ fontSize: 11.5, fontWeight: 600, color: 'var(--risk-critical)' }}>6-Month Schedule Risk Probability</div>
                  <div style={{ fontSize: 19, fontWeight: 700, color: 'var(--text-body)', marginTop: 6 }}>
                    {(v2Result.baseline_probability_6m * 100).toFixed(1)}% → {(v2Result.projected_probability_6m * 100).toFixed(1)}%
                  </div>
                  <div style={{ fontSize: 12, fontWeight: 700, color: v2Result.delta <= 0 ? 'var(--risk-stable)' : 'var(--risk-critical)', marginTop: 2 }}>
                    {v2Result.delta <= 0 ? '↓' : '↑'} {Math.abs(v2Result.delta * 100).toFixed(1)} points
                  </div>
                </div>
              </div>
              {v2Result.unmodeled_adjustments?.length > 0 && (
                <div style={{ marginTop: 12, background: 'var(--info-blue-bg)', borderLeft: '3px solid var(--info-blue)', borderRadius: 8, padding: '10px 14px' }}>
                  <div style={{ fontSize: 11.5, color: 'var(--text-body)' }}>{v2Result.note}</div>
                </div>
              )}
            </>
          )}
        </Card>
      )}

      {detail && (
        <Card title="Risk Score History">
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 8 }}>
            Real historical risk score for this project. The simulator above estimates a one-step projection from the current score — it does not fabricate a future trajectory.
          </div>
          {(() => {
            const { months, scores } = realRiskScoreSeries(history);
            return months.length > 1 ? (
              <LineChart
                width={460}
                height={190}
                yMax={100}
                xLabels={months.map(m => m.slice(2))}
                series={[{ label: 'Risk Score', color: 'var(--brand-navy)', points: scores }]}
              />
            ) : (
              <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Only one snapshot month has a computed risk score for this project — no history to plot yet.</div>
            );
          })()}
        </Card>
      )}
    </div>
  );
}
