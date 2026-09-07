import React, { useState, useEffect, useRef } from 'react';
import { projectsAPI } from '../services/api';
import { toBadgeTier } from '../utils/riskTier';

const TIER_COLOR = {
  critical: 'var(--risk-critical)',
  elevated: 'var(--risk-elevated)',
  stable:   'var(--risk-stable)',
};

function tierColor(tier) {
  const t = toBadgeTier(tier);
  return TIER_COLOR[t] || 'var(--text-secondary)';
}

/**
 * ProjectSearchDropdown
 *
 * Props:
 *   onSelect(project)  — called when user clicks a suggestion
 *   selectedProject    — currently selected project object (for display in trigger)
 *   placeholder        — input placeholder text
 *   width              — container width (default 480)
 */
export default function ProjectSearchDropdown({ onSelect, selectedProject, placeholder = 'Search project by name or ID…', width = 480 }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null); // null = not yet searched
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const [hovered, setHovered] = useState(null);
  const inputRef = useRef(null);
  const containerRef = useRef(null);
  const debounceRef = useRef(null);

  // Debounce search
  useEffect(() => {
    if (!query.trim()) { setResults(null); return; }
    setLoading(true);
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      try {
        const data = await projectsAPI.list(1, 20, { search: query });
        setResults(data?.projects || []);
      } catch {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 280);
    return () => clearTimeout(debounceRef.current);
  }, [query]);

  // Close on outside click
  useEffect(() => {
    function handler(e) {
      if (containerRef.current && !containerRef.current.contains(e.target)) setOpen(false);
    }
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  // Group results by sector
  function groupBySector(projects) {
    const groups = {};
    for (const p of projects) {
      const sector = p.sector || 'Other';
      if (!groups[sector]) groups[sector] = [];
      groups[sector].push(p);
    }
    return groups;
  }

  const groups = results ? groupBySector(results) : {};
  const hasResults = results && results.length > 0;

  function handleSelect(p) {
    setQuery('');
    setResults(null);
    setOpen(false);
    onSelect(p);
  }

  return (
    <div ref={containerRef} style={{ position: 'relative', width }}>
      {/* Input */}
      <div
        style={{
          display: 'flex', alignItems: 'center', gap: 8,
          height: 38, border: `1.5px solid ${open ? 'var(--brand-navy)' : 'var(--border-default)'}`,
          borderRadius: 8, padding: '0 12px', background: '#fff',
          boxShadow: open ? '0 0 0 3px rgba(13,37,87,0.08)' : 'none',
          transition: 'border-color 0.15s, box-shadow 0.15s',
        }}
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--text-disabled)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
        </svg>
        <input
          ref={inputRef}
          value={query}
          placeholder={selectedProject && !open ? selectedProject.project_name : placeholder}
          onChange={e => { setQuery(e.target.value); setOpen(true); }}
          onFocus={() => setOpen(true)}
          style={{
            border: 'none', outline: 'none', fontSize: 13,
            color: 'var(--text-body)', width: '100%', background: 'transparent',
            fontFamily: 'var(--font-sans)',
          }}
        />
        {query && (
          <button
            onClick={() => { setQuery(''); setResults(null); inputRef.current?.focus(); }}
            style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 0, color: 'var(--text-disabled)', fontSize: 16, lineHeight: 1 }}
          >×</button>
        )}
      </div>

      {/* Dropdown */}
      {open && (
        <div style={{
          position: 'absolute', top: 44, left: 0, width: '100%',
          background: '#fff', border: '1px solid var(--border-default)',
          borderRadius: 10, boxShadow: '0 8px 32px rgba(13,37,87,0.14)',
          zIndex: 200, maxHeight: 380, overflowY: 'auto',
        }}>
          {/* Empty state before typing */}
          {!query && !hasResults && (
            <div style={{ padding: '20px 16px', textAlign: 'center' }}>
              <div style={{ fontSize: 22, marginBottom: 6 }}>🔍</div>
              <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--brand-navy)' }}>Search for a project</div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>
                Type a project name, UID, ministry, or state
              </div>
            </div>
          )}

          {/* Loading */}
          {loading && (
            <div style={{ padding: '14px 16px', fontSize: 12, color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ display: 'inline-block', width: 12, height: 12, border: '2px solid var(--border-default)', borderTopColor: 'var(--brand-navy)', borderRadius: '50%', animation: 'spin 0.6s linear infinite' }} />
              Searching…
            </div>
          )}

          {/* No results */}
          {!loading && query && results && results.length === 0 && (
            <div style={{ padding: '20px 16px', textAlign: 'center' }}>
              <div style={{ fontSize: 22, marginBottom: 6 }}>😶</div>
              <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--brand-navy)' }}>No projects found</div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>Try a different name or UID</div>
            </div>
          )}

          {/* Grouped results */}
          {!loading && hasResults && Object.entries(groups).map(([sector, projects]) => (
            <div key={sector}>
              {/* Group header */}
              <div style={{
                padding: '6px 14px 4px',
                fontSize: 10, fontWeight: 700, letterSpacing: '0.06em',
                color: 'var(--text-muted)', textTransform: 'uppercase',
                background: 'var(--bg-page)',
                borderBottom: '1px solid var(--border-light)',
                position: 'sticky', top: 0,
              }}>
                {sector} · {projects.length}
              </div>

              {projects.map(p => {
                const isHov = hovered === p.uid;
                return (
                  <div
                    key={p.uid}
                    onMouseEnter={() => setHovered(p.uid)}
                    onMouseLeave={() => setHovered(null)}
                    onClick={() => handleSelect(p)}
                    style={{
                      display: 'flex', alignItems: 'center', gap: 12,
                      padding: '9px 14px', cursor: 'pointer',
                      background: isHov ? 'var(--brand-indigo-tint, #f0f4ff)' : '#fff',
                      borderBottom: '1px solid var(--border-light)',
                      transition: 'background 0.1s',
                    }}
                  >
                    {/* Risk tier dot */}
                    <span style={{
                      width: 8, height: 8, borderRadius: '50%', flexShrink: 0,
                      background: tierColor(p.risk_tier),
                    }} />

                    {/* Name + meta */}
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{
                        fontSize: 13, fontWeight: 600, color: 'var(--brand-navy)',
                        whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
                      }}>
                        {p.project_name}
                      </div>
                      <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 1 }}>
                        {p.ministry} · {p.state}
                      </div>
                    </div>

                    {/* Risk score pill */}
                    <span style={{
                      fontSize: 11, fontWeight: 700, flexShrink: 0,
                      color: tierColor(p.risk_tier),
                      background: isHov ? '#fff' : 'var(--bg-page)',
                      border: `1px solid ${tierColor(p.risk_tier)}`,
                      borderRadius: 12, padding: '2px 8px',
                    }}>
                      {p.risk_score.toFixed(1)}
                    </span>
                  </div>
                );
              })}
            </div>
          ))}
        </div>
      )}

      {/* Spinner keyframe — injected once */}
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
