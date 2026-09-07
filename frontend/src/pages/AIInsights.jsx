import React, { useState } from 'react';
import { Icon } from '../components/ds/icons/Icon.jsx';
import ProjectRiskAnalysis from './ai-insights/ProjectRiskAnalysis.jsx';
import WhatIfSimulatorPage from './ai-insights/WhatIfSimulatorPage.jsx';
import ModelPerformance from './ai-insights/ModelPerformance.jsx';
import RiskArchetypes from './ai-insights/RiskArchetypes.jsx';

const SUB_ITEMS = [
  { key: 'risk-analysis', label: 'Project Risk Analysis', icon: 'flask-conical' },
  { key: 'what-if', label: 'What-If Simulator', icon: 'test-tube' },
  { key: 'model-performance', label: 'Model Performance', icon: 'bar-chart-2' },
  { key: 'archetypes', label: 'Risk Archetypes', icon: 'grid-3x3' },
];

const PAGES = {
  'risk-analysis': ProjectRiskAnalysis,
  'what-if': WhatIfSimulatorPage,
  'model-performance': ModelPerformance,
  archetypes: RiskArchetypes,
};

export default function AIInsights() {
  const [sub, setSub] = useState('risk-analysis');
  const Page = PAGES[sub];

  return (
    <div style={{ display: 'flex', flexDirection: 'column' }}>
      <div style={{
        display: 'flex', gap: 4, background: '#fff', borderBottom: '1px solid var(--border-light)',
        padding: '0 24px', marginLeft: -24, marginRight: -24, marginTop: -24, marginBottom: 16,
      }}
      >
        {SUB_ITEMS.map(it => {
          const isActive = it.key === sub;
          return (
            <div
              key={it.key}
              onClick={() => setSub(it.key)}
              style={{
                display: 'flex', alignItems: 'center', gap: 6, padding: '13px 16px', cursor: 'pointer',
                borderBottom: isActive ? '3px solid var(--brand-navy)' : '3px solid transparent',
                color: isActive ? 'var(--brand-navy)' : 'var(--text-secondary)',
                fontWeight: isActive ? 600 : 500, fontSize: 13,
              }}
            >
              <Icon name={it.icon} size={16} color={isActive ? 'var(--brand-navy)' : 'var(--text-secondary)'} />
              {it.label}
            </div>
          );
        })}
      </div>
      <Page onBack={() => setSub('risk-analysis')} onNavigate={setSub} />
    </div>
  );
}
