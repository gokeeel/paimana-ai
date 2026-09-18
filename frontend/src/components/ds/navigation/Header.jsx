import React from 'react';
import { Icon } from '../icons/Icon.jsx';
import { getConnectionStatus, subscribeConnectionStatus } from '../../../services/connectionStatus';

// PRD v4.0 §13: "Show a compact Live or Snapshot status indicator. Do not hide data
// provenance completely." Sticky per session — once any read falls back, stays shown.
function ConnectionBadge() {
  const [state, setState] = React.useState(getConnectionStatus());
  React.useEffect(() => subscribeConnectionStatus(setState), []);
  if (state.status === 'live') {
    return React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 5 } },
      React.createElement('span', { style: { width: 7, height: 7, borderRadius: '50%', background: '#4ADE80', flexShrink: 0 } }),
      React.createElement('span', { style: { fontSize: 10.5, opacity: 0.85 } }, 'Live'));
  }
  const label = state.status === 'snapshot' ? 'Snapshot' : 'Reconnecting';
  const title = state.status === 'snapshot'
    ? `Showing a saved snapshot${state.snapshotDate ? ` from ${state.snapshotDate}` : ''} — the live backend is slow or unavailable. Data will refresh automatically once it responds.`
    : 'Live backend and snapshot both unavailable for this data.';
  return React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 5 }, title },
    React.createElement('span', { style: { width: 7, height: 7, borderRadius: '50%', background: '#FBBF24', flexShrink: 0 } }),
    React.createElement('span', { style: { fontSize: 10.5, opacity: 0.85 } }, label));
}

function Toggle({ on, onChange }) {
  return React.createElement('span', {
    onClick: () => onChange(!on),
    style: { width: 34, height: 18, borderRadius: 10, background: on ? 'var(--brand-navy)' : 'var(--border-default)', position: 'relative', cursor: 'pointer', flexShrink: 0, display: 'inline-block', transition: 'background 0.15s' },
  }, React.createElement('span', { style: { position: 'absolute', top: 2, left: on ? 18 : 2, width: 14, height: 14, borderRadius: '50%', background: '#fff', transition: 'left 0.15s' } }));
}

function Field({ label, value, editable, onChange }) {
  return React.createElement('div', null,
    React.createElement('div', { style: { fontSize: 10, color: 'var(--text-muted)', marginBottom: 3 } }, label),
    editable
      ? React.createElement('input', { value, onChange: e => onChange(e.target.value), style: { width: '100%', fontSize: 12.5, color: 'var(--text-body)', background: '#fff', border: '1px solid var(--border-default)', borderRadius: 6, padding: '6px 8px', fontFamily: 'var(--font-sans)' } })
      : React.createElement('div', { style: { fontSize: 12.5, color: 'var(--text-body)', background: '#fff', padding: '6px 0' } }, value));
}

function SettingRow({ label, sub, control }) {
  return React.createElement('div', { style: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '9px 0', borderBottom: '1px solid var(--border-table)' } },
    React.createElement('div', null,
      React.createElement('div', { style: { fontSize: 12, color: 'var(--text-body)', fontWeight: 500 } }, label),
      sub && React.createElement('div', { style: { fontSize: 10, color: 'var(--text-muted)' } }, sub)),
    control);
}

export function Header({ dataAsOf = '', lastUpdated = '', notifCount = 0, userInitials = 'DO', userName = 'Duty Officer', userRole = 'Officer', onBellClick, onLogout }) {
  const [menuOpen, setMenuOpen] = React.useState(false);
  const [panel, setPanel] = React.useState(null);
  const [logoutHover, setLogoutHover] = React.useState(false);
  const [profile, setProfile] = React.useState({ email: '', mobile: '', altContact: '' });
  const [settings, setSettings] = React.useState({ emailAlerts: true, smsAlerts: false, twoFactor: true, highContrast: false, language: 'English', landing: 'Overview', refresh: '15 min', session: '30 min', fontSize: 'Medium' });
  const setP = (k, v) => setProfile(s => ({ ...s, [k]: v }));
  const setS = (k, v) => setSettings(s => ({ ...s, [k]: v }));

  const identityBlock = React.createElement('div', { style: { display: 'flex', gap: 10, alignItems: 'center', padding: '14px 16px', borderBottom: '1px solid var(--border-light)' } },
    React.createElement('div', { style: { width: 40, height: 40, borderRadius: '50%', background: 'var(--brand-navy)', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14, fontWeight: 700, flexShrink: 0 } }, userInitials),
    React.createElement('div', null,
      React.createElement('div', { style: { fontSize: 13, fontWeight: 700, color: 'var(--brand-navy)' } }, userName),
      React.createElement('div', { style: { fontSize: 10.5, color: 'var(--text-secondary)' } }, `${userRole} \u00B7 Ministry of Statistics and Programme Implementation`)));

  const menuList = React.createElement('div', { style: { padding: 6 } },
    [
      { key: 'profile', icon: 'user', label: 'Profile' },
      { key: 'settings', icon: 'settings', label: 'Settings' },
    ].map(item => React.createElement('div', {
      key: item.key, onClick: () => setPanel(item.key),
      style: { display: 'flex', alignItems: 'center', gap: 10, padding: '9px 10px', borderRadius: 6, cursor: 'pointer', fontSize: 12.5, color: 'var(--text-body)' },
      onMouseEnter: e => e.currentTarget.style.background = 'var(--bg-page)',
      onMouseLeave: e => e.currentTarget.style.background = 'transparent',
    }, React.createElement(Icon, { name: item.icon, size: 15, color: 'var(--text-secondary)' }), item.label)),
    React.createElement('div', { style: { height: 1, background: 'var(--border-light)', margin: '4px 6px' } }),
    React.createElement('div', {
      onMouseEnter: () => setLogoutHover(true), onMouseLeave: () => setLogoutHover(false),
      style: { position: 'relative' },
    },
      React.createElement('div', {
        style: { display: 'flex', alignItems: 'center', gap: 10, padding: '9px 10px', borderRadius: 6, cursor: 'pointer', fontSize: 12.5, color: 'var(--risk-critical)' },
      }, React.createElement(Icon, { name: 'log-out', size: 15, color: 'var(--risk-critical)' }), 'Log Out'),
      logoutHover && React.createElement('div', {
        style: { position: 'absolute', right: '100%', top: 0, marginRight: 8, width: 220, background: '#fff', border: '1px solid var(--border-default)', borderRadius: 8, boxShadow: 'var(--shadow-drawer)', padding: 12, zIndex: 10 },
      },
        React.createElement('div', { style: { fontSize: 11.5, color: 'var(--text-body)', lineHeight: 1.4, marginBottom: 8 } }, 'You will be signed out of PAIMANA-AI. Any unsaved filters or draft views will be lost.'),
        React.createElement('div', {
          onClick: () => { setMenuOpen(false); onLogout && onLogout(); },
          style: { fontSize: 12, fontWeight: 600, color: '#fff', background: 'var(--risk-critical)', borderRadius: 6, padding: '6px 10px', textAlign: 'center', cursor: 'pointer' },
        }, 'Confirm Log Out'))));

  const profilePanel = React.createElement('div', { style: { padding: 16, width: 300 } },
    React.createElement('div', { onClick: () => setPanel(null), style: { display: 'flex', alignItems: 'center', gap: 6, fontSize: 11.5, color: 'var(--info-blue)', cursor: 'pointer', marginBottom: 10 } },
      React.createElement(Icon, { name: 'arrow-left', size: 13 }), 'Back'),
    React.createElement('div', { style: { fontSize: 14, fontWeight: 700, color: 'var(--brand-navy)', marginBottom: 2 } }, 'Profile'),
    React.createElement('div', { style: { fontSize: 10.5, color: 'var(--text-muted)', marginBottom: 12, lineHeight: 1.4 } }, 'This build has no login system yet \u2014 the fields below are placeholders, not a real service record.'),
    React.createElement('div', { style: { fontSize: 10.5, fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: 0.4, marginBottom: 6 } }, 'Service Record (read-only)'),
    React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 14 } },
      React.createElement(Field, { label: 'Full Name', value: userName }),
      React.createElement(Field, { label: 'Employee / CPMS ID', value: '\u2014' }),
      React.createElement(Field, { label: 'Ministry / Department', value: 'Ministry of Statistics and Programme Implementation' }),
      React.createElement(Field, { label: 'Designation', value: userRole }),
      React.createElement(Field, { label: 'Date of Joining', value: '\u2014' })),
    React.createElement('div', { style: { fontSize: 10.5, fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: 0.4, marginBottom: 6 } }, 'Contact Details (editable)'),
    React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 14 } },
      React.createElement(Field, { label: 'Official Email', value: profile.email, editable: true, onChange: v => setP('email', v) }),
      React.createElement(Field, { label: 'Mobile Number', value: profile.mobile, editable: true, onChange: v => setP('mobile', v) }),
      React.createElement(Field, { label: 'Alternate Contact', value: profile.altContact, editable: true, onChange: v => setP('altContact', v) })),
    React.createElement('div', {
      onClick: () => setPanel(null),
      style: { fontSize: 12.5, fontWeight: 600, color: '#fff', background: 'var(--brand-navy)', borderRadius: 6, padding: '9px 0', textAlign: 'center', cursor: 'pointer' },
    }, 'Save Changes'));

  const settingsPanel = React.createElement('div', { style: { padding: 16, width: 300 } },
    React.createElement('div', { onClick: () => setPanel(null), style: { display: 'flex', alignItems: 'center', gap: 6, fontSize: 11.5, color: 'var(--info-blue)', cursor: 'pointer', marginBottom: 10 } },
      React.createElement(Icon, { name: 'arrow-left', size: 13 }), 'Back'),
    React.createElement('div', { style: { fontSize: 14, fontWeight: 700, color: 'var(--brand-navy)', marginBottom: 10 } }, 'Settings'),
    React.createElement('div', { style: { display: 'flex', flexDirection: 'column' } },
      React.createElement(SettingRow, { label: 'Language', control: React.createElement('select', { value: settings.language, onChange: e => setS('language', e.target.value), style: { fontSize: 11.5, color: 'var(--text-body)', background: '#fff', border: '1px solid var(--border-default)', borderRadius: 6, padding: '4px 6px' } }, React.createElement('option', null, 'English'), React.createElement('option', null, 'Hindi')) }),
      React.createElement(SettingRow, { label: 'Default Landing Page', control: React.createElement('select', { value: settings.landing, onChange: e => setS('landing', e.target.value), style: { fontSize: 11.5, color: 'var(--text-body)', background: '#fff', border: '1px solid var(--border-default)', borderRadius: 6, padding: '4px 6px' } }, ['Overview', 'Alerts', 'Analytics'].map(o => React.createElement('option', { key: o }, o))) }),
      React.createElement(SettingRow, { label: 'Email Alerts', sub: 'High-risk project notifications', control: React.createElement(Toggle, { on: settings.emailAlerts, onChange: v => setS('emailAlerts', v) }) }),
      React.createElement(SettingRow, { label: 'SMS Alerts', sub: 'Critical cost/time escalations', control: React.createElement(Toggle, { on: settings.smsAlerts, onChange: v => setS('smsAlerts', v) }) }),
      React.createElement(SettingRow, { label: 'Dashboard Refresh', control: React.createElement('select', { value: settings.refresh, onChange: e => setS('refresh', e.target.value), style: { fontSize: 11.5, color: 'var(--text-body)', background: '#fff', border: '1px solid var(--border-default)', borderRadius: 6, padding: '4px 6px' } }, ['15 min', '1 hr', 'Manual'].map(o => React.createElement('option', { key: o }, o))) }),
      React.createElement(SettingRow, { label: 'Two-Factor Authentication', sub: 'Mandatory for CPMS-linked accounts', control: React.createElement(Toggle, { on: settings.twoFactor, onChange: v => setS('twoFactor', v) }) }),
      React.createElement(SettingRow, { label: 'Session Timeout', control: React.createElement('select', { value: settings.session, onChange: e => setS('session', e.target.value), style: { fontSize: 11.5, color: 'var(--text-body)', background: '#fff', border: '1px solid var(--border-default)', borderRadius: 6, padding: '4px 6px' } }, ['15 min', '30 min', '60 min'].map(o => React.createElement('option', { key: o }, o))) }),
      React.createElement(SettingRow, { label: 'High Contrast Mode', control: React.createElement(Toggle, { on: settings.highContrast, onChange: v => setS('highContrast', v) }) }),
      React.createElement(SettingRow, { label: 'Font Size', control: React.createElement('select', { value: settings.fontSize, onChange: e => setS('fontSize', e.target.value), style: { fontSize: 11.5, color: 'var(--text-body)', background: '#fff', border: '1px solid var(--border-default)', borderRadius: 6, padding: '4px 6px' } }, ['Small', 'Medium', 'Large'].map(o => React.createElement('option', { key: o }, o))) })),
    React.createElement('div', {
      onClick: () => setPanel(null),
      style: { marginTop: 14, fontSize: 12.5, fontWeight: 600, color: '#fff', background: 'var(--brand-navy)', borderRadius: 6, padding: '9px 0', textAlign: 'center', cursor: 'pointer' },
    }, 'Save Settings'));

  const dropdown = React.createElement('div', {
    style: { position: 'absolute', top: 52, right: 0, background: '#fff', border: '1px solid var(--border-light)', borderRadius: 10, boxShadow: 'var(--shadow-drawer)', zIndex: 20, minWidth: 240, color: 'var(--text-body)' },
  }, panel === 'profile' ? profilePanel : panel === 'settings' ? settingsPanel : React.createElement(React.Fragment, null, identityBlock, menuList));

  return React.createElement('header', {
    style: {
      height: 'var(--header-height)', background: 'var(--header-gradient)',
      display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      padding: '0 20px', fontFamily: 'var(--font-sans)', color: '#fff',
      position: 'relative', flexShrink: 0,
      borderBottom: '2px solid rgba(255,255,255,0.12)',
    },
  },
    // ── Left: MOSPI logo + ministry name ────────────────────────────────────
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 12, flex: 1 } },
      React.createElement('img', {
        src: '/Logo-MOSPI.png',
        alt: 'MoSPI',
        style: { height: 44, width: 'auto', objectFit: 'contain', filter: 'brightness(0) invert(1)' },
      }),
      React.createElement('div', { style: { width: 1, height: 36, background: 'rgba(255,255,255,0.25)' } }),
      React.createElement('div', null,
        React.createElement('div', { style: { fontSize: 11, fontWeight: 600, opacity: 0.95, lineHeight: 1.3 } },
          'Ministry of Statistics and Programme Implementation'),
        React.createElement('div', { style: { fontSize: 10, opacity: 0.7 } },
          'Government of India'))),

    // ── Centre: product identity ─────────────────────────────────────────────
    React.createElement('div', {
      style: {
        display: 'flex', alignItems: 'center', gap: 12,
        position: 'absolute', left: '50%', transform: 'translateX(-50%)',
      },
    },
      React.createElement('img', {
        src: '/logo-paimana.png',
        alt: 'PAIMANA-AI',
        style: { height: 32, width: 'auto', objectFit: 'contain', filter: 'brightness(0) invert(1)' },
      }),
      React.createElement('div', { style: { width: 1, height: 28, background: 'rgba(255,255,255,0.25)' } }),
      React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 8 } },
        React.createElement('div', null,
          React.createElement('div', { style: { fontSize: 11, fontWeight: 500, opacity: 0.85, whiteSpace: 'nowrap' } },
            'Predictive Analytics & Early Warning System'),
          React.createElement('div', { style: { fontSize: 9.5, fontStyle: 'italic', color: 'rgba(180,210,255,0.9)', whiteSpace: 'nowrap' } },
            'From Data to Decisions. For a Stronger India.')),
        React.createElement('img', {
          src: '/data-for-dev.png',
          alt: 'Data for Dev',
          style: { height: 58, width: 'auto', objectFit: 'contain', marginLeft: 32 },
        }))),

    // ── Right: data timestamp + bell + user ──────────────────────────────────
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 18, flex: 1, justifyContent: 'flex-end' } },
      React.createElement(ConnectionBadge),
      React.createElement('div', { style: { textAlign: 'right' } },
        React.createElement('div', { style: { fontSize: 9.5, color: 'var(--brand-sky)', opacity: 0.8 } }, 'Data as of'),
        React.createElement('div', { style: { fontSize: 14, fontWeight: 700, lineHeight: 1.2 } }, dataAsOf)),
      React.createElement('div', {
        onClick: () => { setMenuOpen(false); onBellClick && onBellClick(); },
        style: { position: 'relative', cursor: onBellClick ? 'pointer' : 'default' },
        title: 'View alerts',
      },
        React.createElement(Icon, { name: 'bell', size: 20, color: '#fff' }),
        notifCount > 0 && React.createElement('span', {
          style: { position: 'absolute', top: -6, right: -8, background: 'var(--alert-red)', color: '#fff', fontSize: 9, fontWeight: 700, borderRadius: '50%', width: 18, height: 18, display: 'flex', alignItems: 'center', justifyContent: 'center' },
        }, notifCount)),
      React.createElement('div', {
        onClick: () => { setMenuOpen(o => !o); setPanel(null); },
        style: { display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' },
      },
        React.createElement('div', {
          style: { width: 34, height: 34, borderRadius: '50%', background: 'rgba(255,255,255,0.15)', border: '1px solid rgba(255,255,255,0.3)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, fontWeight: 700 },
        }, userInitials),
        React.createElement('div', null,
          React.createElement('div', { style: { fontSize: 12, fontWeight: 500 } }, userName),
          React.createElement('div', { style: { fontSize: 10, color: 'var(--brand-sky)', opacity: 0.85 } }, userRole)),
        React.createElement(Icon, { name: 'chevron-down', size: 14, color: '#fff' })),
      menuOpen && dropdown));
}
