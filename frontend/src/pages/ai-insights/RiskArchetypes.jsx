import React from 'react';
import { Card } from '../../components/ds/core/Card.jsx';
import { Icon } from '../../components/ds/icons/Icon.jsx';

export default function RiskArchetypes({ onBack }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
          <a style={{ color: 'var(--info-blue)', cursor: 'pointer' }} onClick={onBack}>AI Insights</a> &gt; Risk Archetypes
        </div>
        <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>Risk Archetypes</div>
        <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>Understand common risk patterns across infrastructure projects and identify early signals.</div>
      </div>

      <Card style={{ textAlign: 'center', padding: '48px 24px' }}>
        <Icon name="network" size={40} color="var(--text-muted)" />
        <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--brand-navy)', marginTop: 12 }}>Not yet available</div>
        <div style={{ fontSize: 13, color: 'var(--text-secondary)', marginTop: 8, maxWidth: 520, marginLeft: 'auto', marginRight: 'auto', lineHeight: 1.6 }}>
          This page would show project clusters (e.g. "Delayed Starter", "Cost Escalation Prone") discovered via
          unsupervised learning over engineered project features. No such clustering has been run in this pipeline —
          <code style={{ background: 'var(--bg-page)', padding: '1px 5px', borderRadius: 4 }}>model_data/</code> contains
          only the two supervised classifiers (slippage, cost overrun) and their SHAP explanations, not a cluster model
          or per-project archetype assignments.
        </div>
        <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 16 }}>
          Building this for real requires: choosing a feature set for clustering, running k-means (or similar) over the
          panel data, persisting per-project archetype labels, and exposing a new backend endpoint — none of which exists yet.
        </div>
      </Card>
    </div>
  );
}
