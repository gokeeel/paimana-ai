import React from 'react';
import { Card } from '../../components/ds/core/Card.jsx';
import { Icon } from '../../components/ds/icons/Icon.jsx';
import { GroupedBarChart } from '../../components/charts.jsx';
import { analystAPI } from '../../services/api';
import { useFetch } from '../../hooks/useFetch';

export default function ModelPerformance({ onBack }) {
  const { data: comparison } = useFetch(() => analystAPI.getModelComparison());
  const { data: features } = useFetch(() => analystAPI.getFeatureImportance());
  const { data: temporalEval } = useFetch(() => analystAPI.getTemporalEval());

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
