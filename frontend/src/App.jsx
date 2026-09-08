import React, { useState } from 'react';
import { Header } from './components/ds/navigation/Header.jsx';
import { Sidebar } from './components/ds/navigation/Sidebar.jsx';
import Overview from './pages/Overview';
import Projects from './pages/Projects';
import Alerts from './pages/Alerts';
import Analytics from './pages/Analytics';
import AIInsights from './pages/AIInsights';
import ChatBot from './components/ChatBot.jsx';
import { portfolioAPI, alertsAPI } from './services/api';
import { useFetch } from './hooks/useFetch';
import { formatMonth } from './utils/format';

const PAGES = {
  overview: Overview,
  projects: Projects,
  alerts: Alerts,
  analytics: Analytics,
  'ai-insights': AIInsights,
};

export default function App() {
  const [nav, setNav] = useState('overview');
  const [navParams, setNavParams] = useState({});
  const Page = PAGES[nav] || Overview;

  function handleNavigate(page, params = {}) {
    setNavParams(params);
    setNav(page);
  }

  const { data: summary } = useFetch(() => portfolioAPI.getSummary());
  const { data: alertDist } = useFetch(() => alertsAPI.getDistribution());

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Header
        onBellClick={() => setNav('alerts')}
        dataAsOf={summary?.report_month ? formatMonth(summary.report_month) : ''}
        lastUpdated=""
        notifCount={alertDist?.total || 0}
        userInitials="DO"
        userName="Duty Officer"
        userRole="Officer"
      />
      <div style={{ display: 'flex', flex: 1, alignItems: 'stretch' }}>
        <Sidebar active={nav} onSelect={setNav} alertCount={alertDist?.total || 0} />
        <div style={{ flex: 1, background: 'var(--bg-page)', padding: 24, minWidth: 0, overflowY: 'auto' }}>
          <Page onNavigate={handleNavigate} navParams={navParams} />
        </div>
      </div>
      <footer style={{
        height: 36, background: '#fff', borderTop: '1px solid var(--border-light)',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '0 20px', fontSize: 10, color: 'var(--text-secondary)',
      }}
      >
        <span>PAIMANA | Ministry of Statistics and Programme Implementation (MoSPI) | Government of India</span>
        <span style={{ display: 'flex', gap: 12 }}>
          {['About', 'Help', 'Feedback', 'Privacy Policy', 'Disclaimer'].map(l => (
            <a key={l} style={{ color: 'var(--brand-navy)', fontWeight: 500, cursor: 'pointer' }}>{l}</a>
          ))}
        </span>
        <span style={{ color: 'var(--risk-stable)', fontWeight: 500 }}>Building Infrastructure for a Developed India</span>
      </footer>
      <ChatBot activePage={nav} />
    </div>
  );
}
