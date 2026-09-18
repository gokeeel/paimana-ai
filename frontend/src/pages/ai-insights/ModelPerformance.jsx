import React from 'react';
import { Card } from '../../components/ds/core/Card.jsx';
import { Badge } from '../../components/ds/core/Badge.jsx';
import { Icon } from '../../components/ds/icons/Icon.jsx';
import { GroupedBarChart } from '../../components/charts.jsx';
import { analystAPI } from '../../services/api';
import { useFetch } from '../../hooks/useFetch';

function pct(x, digits = 1) { return `${(x * 100).toFixed(digits)}%`; }

function ModelTrustSection({ trust }) {
  if (!trust) return null;
  const s = trust.schedule_risk;
  const c = trust.cost_risk;
  return (
    <Card style={{ border: '1px solid var(--brand-navy)', boxShadow: 'var(--shadow-card)' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
        <Icon name="shield-check" size={18} color="var(--brand-navy)" />
        <span style={{ fontSize: 16, fontWeight: 700, color: 'var(--brand-navy)' }}>Model Trust &amp; Validation</span>
      </div>
      <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginBottom: 14 }}>
        Real diagnostic results, not illustrative numbers — leakage audit, monotonicity guarantee, and
        probability calibration for the production schedule-risk model.
      </div>

      {/* The leakage story */}
      <div style={{ background: 'var(--bg-page)', borderRadius: 8, padding: 14, marginBottom: 14 }}>
        <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--brand-navy)', marginBottom: 8 }}>
          The target was rebuilt after a leakage audit caught it cheating
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <div style={{ flex: 1, textAlign: 'center' }}>
            <div style={{ fontSize: 10.5, color: 'var(--text-secondary)' }}>Old target (same-month state)</div>
            <div style={{ fontSize: 26, fontWeight: 700, color: 'var(--risk-critical)' }}>{s.old_retrospective_target.roc_auc.toFixed(3)}</div>
            <div style={{ fontSize: 10, color: 'var(--risk-critical)' }}>ROC-AUC — meaningless, not a forecast</div>
          </div>
          <Icon name="arrow-right" size={20} color="var(--text-muted)" />
          <div style={{ flex: 1, textAlign: 'center' }}>
            <div style={{ fontSize: 10.5, color: 'var(--text-secondary)' }}>New target (6-month forward)</div>
            <div style={{ fontSize: 26, fontWeight: 700, color: 'var(--risk-stable)' }}>{s.prospective_target.temporal_holdout_roc_auc.toFixed(3)}</div>
            <div style={{ fontSize: 10, color: 'var(--risk-stable)' }}>ROC-AUC on genuine future data</div>
          </div>
        </div>
        <div style={{ fontSize: 10.5, color: 'var(--text-body)', marginTop: 10, lineHeight: 1.5 }}>
          {s.old_retrospective_target.verdict} Leakage ablation on the new target: removing deadline-proximity
          features changes the score by <b>{s.prospective_target.leakage_ablation_drop_deadline_proximity.toFixed(3)}</b> —
          the signal comes from execution behaviour, not a restated calendar fact. Shuffled-label sanity check:{' '}
          <b>{s.prospective_target.label_permutation_shuffled_auc.toFixed(3)}</b> (≈ random, as it must be).
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12 }}>
        <div style={{ background: 'var(--info-blue-bg)', borderRadius: 8, padding: 12 }}>
          <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--info-blue)', marginBottom: 4 }}>Monotonic Guarantee</div>
          <div style={{ fontSize: 10.5, color: 'var(--text-body)', lineHeight: 1.45, marginBottom: 6 }}>
            {s.monotonic_constraint.constrained_features.length} features constrained so improving execution
            pace can never raise predicted risk — a real anomaly the What-If simulator surfaced, now fixed
            (4/5 sampled projects affected → 0/5).
          </div>
          <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--info-blue)' }}>
            Alert precision {pct(s.monotonic_constraint.precision_before, 0)} → {pct(s.monotonic_constraint.precision_after, 0)}
          </div>
          <div style={{ fontSize: 9.5, color: 'var(--text-muted)' }}>Discrimination cost: {s.monotonic_constraint.discrimination_cost.toFixed(4)} ROC-AUC</div>
        </div>

        <div style={{ background: 'var(--info-purple-bg)', borderRadius: 8, padding: 12 }}>
          <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--info-purple)', marginBottom: 4 }}>Calibrated Probabilities</div>
          <div style={{ fontSize: 10.5, color: 'var(--text-body)', lineHeight: 1.45, marginBottom: 6 }}>
            Sigmoid calibration chosen over isotonic after testing both — isotonic scored better on paper but
            cost 3.2 ROC-AUC points. Sigmoid keeps discrimination and still improves calibration.
          </div>
          <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--info-purple)' }}>
            Brier {s.calibration.brier_before.toFixed(3)} → {s.calibration.brier_after.toFixed(3)}
          </div>
          <div style={{ fontSize: 9.5, color: 'var(--text-muted)' }}>ROC-AUC held: {s.calibration.roc_auc_before.toFixed(3)} → {s.calibration.roc_auc_after.toFixed(3)}</div>
        </div>

        <div style={{ background: 'var(--risk-elevated-bg)', borderRadius: 8, padding: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
            <span style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--risk-elevated-strong)' }}>Cost-Risk Model</span>
            <Badge tier="medium" label="Research" style={{ fontSize: 9, padding: '2px 7px' }} />
          </div>
          <div style={{ fontSize: 10.5, color: 'var(--text-body)', lineHeight: 1.45, marginBottom: 6 }}>
            Same leakage fix applied to cost — structurally confirmed clean, but the true problem is hard.
            Not wired into any officer-facing surface.
          </div>
          <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--risk-elevated-strong)' }}>
            Holdout {c.temporal_holdout_roc_auc.toFixed(3)} vs. CV {c.cv_roc_auc.toFixed(3)}
          </div>
          <div style={{ fontSize: 9.5, color: 'var(--text-muted)' }}>Precision @ 0.5: {pct(c.precision_at_threshold, 1)}</div>
        </div>
      </div>
    </Card>
  );
}

export default function ModelPerformance({ onBack }) {
  const { data: comparison } = useFetch(() => analystAPI.getModelComparison());
  const { data: features } = useFetch(() => analystAPI.getFeatureImportance());
  const { data: temporalEval } = useFetch(() => analystAPI.getTemporalEval());
  const { data: trust } = useFetch(() => analystAPI.getModelTrust());

  if (!comparison || !features) {
    return <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>;
  }

  // Only rows with a real ROC-AUC (classification tasks) can feed the bar chart / headline cards —
  // the MAE/pinball-loss rows (regression + quantile targets) aren't comparable on the same axis.
  const classifRows = comparison.filter(r => r.roc_auc !== '-');
  const modelRows = classifRows.filter(r => r.model === 'model');
  const baselineRows = classifRows.filter(r => r.model !== 'model');

  const avg = arr => arr.reduce((s, x) => s + x, 0) / arr.length;
  const avgRocAuc = avg(modelRows.map(r => parseFloat(r.roc_auc)));
  const avgPrAuc = avg(modelRows.map(r => parseFloat(r.pr_auc)));
  const avgPrecision = avg(modelRows.map(r => parseFloat(r.precision_at_top10)));
  const avgBaselineRoc = avg(baselineRows.map(r => parseFloat(r.roc_auc)));
  const improvementPct = ((avgRocAuc - avgBaselineRoc) / avgBaselineRoc * 100);

  const metricCards = [
    { icon: 'target', color: 'var(--info-blue)', bg: 'var(--info-blue-bg)', v: avgRocAuc.toFixed(3), l: 'ROC-AUC (Avg, model)' },
    { icon: 'bar-chart-2', color: 'var(--info-purple)', bg: 'var(--info-purple-bg)', v: avgPrAuc.toFixed(3), l: 'PR-AUC (Avg, model)' },
    { icon: 'check-circle-2', color: 'var(--risk-stable)', bg: 'var(--risk-stable-bg)', v: avgPrecision.toFixed(3), l: 'Precision @ Top 10% (Avg)' },
    { icon: 'trending-up', color: 'var(--risk-elevated-strong)', bg: 'var(--risk-elevated-bg)', v: avgBaselineRoc.toFixed(3), l: 'ROC-AUC (Avg, baseline)' },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
            <a style={{ color: 'var(--info-blue)', cursor: 'pointer' }} onClick={onBack}>AI Insights</a> &gt; Model Performance
          </div>
          <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>Model Performance</div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>Real evaluation results from a temporal holdout — model trained on earlier months, tested on later ones it never saw.</div>
        </div>
      </div>

      <ModelTrustSection trust={trust} />

      <div style={{ display: 'flex', gap: 12 }}>
        {metricCards.map(m => (
          <Card key={m.l} style={{ flex: 1 }}>
            <div style={{ width: 36, height: 36, borderRadius: '50%', background: m.bg, display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 8 }}>
              <Icon name={m.icon} size={17} color={m.color} />
            </div>
            <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>{m.v}</div>
            <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{m.l}</div>
          </Card>
        ))}
        <Card style={{ flex: 1, background: 'var(--info-blue-bg)', boxShadow: 'none' }}>
          <Icon name="network" size={26} color="var(--info-blue)" />
          <div style={{ fontSize: 12, color: 'var(--info-blue)', fontWeight: 500, marginTop: 8, lineHeight: 1.4 }}>
            The model shows <b>{improvementPct.toFixed(0)}% higher ROC-AUC</b> than the heuristic baseline, averaged across time-overrun and cost-overrun classification tasks.
          </div>
        </Card>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: 16 }}>
        <Card title="Model vs. Baseline (ROC-AUC)" action={<span style={{ fontSize: 9, color: 'var(--info-blue)', background: 'var(--info-blue-bg)', borderRadius: 12, padding: '2px 8px' }}>Higher is better</span>}>
          <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 8 }}>HistGradientBoosting model vs. a simple heuristic baseline — real temporal-holdout numbers</div>
          <GroupedBarChart
            groups={modelRows.map((r, i) => ({ label: r.target.replace('time: ', '').replace('cost: ', ''), values: [parseFloat(r.roc_auc), parseFloat(baselineRows[i]?.roc_auc || 0)] }))}
            seriesLabels={['Model', 'Baseline']}
            seriesColors={['var(--brand-navy)', 'var(--brand-sky)']}
            yMax={1}
          />
        </Card>

        <Card title="Top Feature Importance (SHAP)">
          <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 8 }}>Mean |SHAP value| for time-overrun predictions, from shap_global.csv</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 7 }}>
            {features.slice(0, 8).map(f => {
              const max = Math.max(...features.slice(0, 8).map(x => x.mean_abs_shap_time));
              return (
                <div key={f.feature} style={{ display: 'grid', gridTemplateColumns: '160px 1fr 46px', alignItems: 'center', gap: 8 }}>
                  <span style={{ fontSize: 11, color: 'var(--text-body)', textAlign: 'right' }}>{f.label}</span>
                  <div style={{ height: 18, background: 'var(--border-table)', borderRadius: 2 }}>
                    <div style={{ height: '100%', width: `${(f.mean_abs_shap_time / max) * 100}%`, background: 'var(--sector-bar-gradient)', borderRadius: 2 }} />
                  </div>
                  <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--brand-navy)' }}>{f.mean_abs_shap_time.toFixed(3)}</span>
                </div>
              );
            })}
          </div>
        </Card>
      </div>

      <Card title="Performance Metrics (Detailed)">
        <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 8 }}>All 8 evaluated target/model combinations — real, unfiltered</div>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontFamily: 'var(--font-sans)' }}>
          <thead>
            <tr>
              {['Target', 'Model', 'ROC-AUC', 'PR-AUC', 'Precision@Top10%', 'Other'].map(h => (
                <th key={h} style={{ fontSize: 9.5, fontWeight: 600, color: 'var(--text-secondary)', textAlign: 'left', padding: '6px 8px', textTransform: 'uppercase' }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {comparison.map((m, i) => (
              <tr key={i} style={{ borderBottom: '1px solid var(--border-table)' }}>
                <td style={{ fontSize: 11.5, color: 'var(--text-body)', padding: '7px 8px' }}>{m.target}</td>
                <td style={{ fontSize: 11.5, color: 'var(--text-body)', padding: '7px 8px' }}>{m.model}</td>
                <td style={{ fontSize: 11.5, color: 'var(--text-body)', textAlign: 'center' }}>{m.roc_auc}</td>
                <td style={{ fontSize: 11.5, color: 'var(--text-body)', textAlign: 'center' }}>{m.pr_auc}</td>
                <td style={{ fontSize: 11.5, color: 'var(--text-body)', textAlign: 'center' }}>{m.precision_at_top10}</td>
                <td style={{ fontSize: 11.5, color: 'var(--text-body)', textAlign: 'center' }}>{m.other}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card title="Temporal Holdout Evaluation Report (real, per-sector / per-ministry breakdown)">
        <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 8 }}>
          Trained on earlier months, tested on later ones — includes confusion-matrix counts and ROC-AUC broken down by sector and ministry.
          Shown as the pipeline's own raw report rather than a redesigned chart, since no ROC-curve threshold sweep is currently persisted for charting.
        </div>
        {temporalEval?.text ? (
          <pre style={{ fontSize: 11, lineHeight: 1.5, color: 'var(--text-body)', background: 'var(--bg-page)', borderRadius: 8, padding: 16, overflowX: 'auto', maxHeight: 420, overflowY: 'auto', margin: 0 }}>
            {temporalEval.text}
          </pre>
        ) : <div style={{ color: 'var(--text-secondary)', fontSize: 12 }}>Loading...</div>}
      </Card>
    </div>
  );
}
