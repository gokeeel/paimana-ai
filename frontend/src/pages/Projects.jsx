import React, { useState } from 'react';
import { Card } from '../components/ds/core/Card.jsx';
import { Badge } from '../components/ds/core/Badge.jsx';
import { Button } from '../components/ds/core/Button.jsx';
import { Table } from '../components/ds/data/Table.jsx';
import { ProgressBar } from '../components/ds/data/ProgressBar.jsx';
import { Select } from '../components/ds/forms/Select.jsx';
import { SearchInput } from '../components/ds/forms/SearchInput.jsx';
import { RangeSlider } from '../components/ds/forms/Slider.jsx';
import { Tabs } from '../components/ds/navigation/Tabs.jsx';
import { Pagination } from '../components/ds/navigation/Pagination.jsx';
import { Icon } from '../components/ds/icons/Icon.jsx';
import { projectsAPI, portfolioAPI, analyticsAPI, alertsAPI, filtersAPI } from '../services/api';
import { useFetch } from '../hooks/useFetch';
import { toBadgeTier } from '../utils/riskTier';
import { downloadCsv } from '../utils/csv';

export default function Projects({ navParams = {} }) {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState('risk_score');
  const [sortOrder, setSortOrder] = useState('desc');
  const [ministry, setMinistry] = useState('');
  const [sector, setSector] = useState('');
  const [state, setState] = useState(navParams.state || '');
  const [costRange, setCostRange] = useState(null);
  const [selectedUid, setSelectedUid] = useState(null);
  const [drawerTab, setDrawerTab] = useState('Overview');
  const [exporting, setExporting] = useState(false);

  const filters = {
    search, sort_by: sortBy, sort_order: sortOrder, ministry, sector,
    ...(state ? { state } : {}),
    ...(costRange ? { cost_min: costRange[0], cost_max: costRange[1] } : {}),
  };

  const { data: list, loading, error } = useFetch(() => projectsAPI.list(page, 10, filters), [page, JSON.stringify(filters)]);
  const { data: detail } = useFetch(() => (selectedUid ? projectsAPI.getDetail(selectedUid) : Promise.resolve(null)), [selectedUid]);
  const { data: history } = useFetch(() => (selectedUid ? projectsAPI.getHistory(selectedUid) : Promise.resolve(null)), [selectedUid]);

  const { data: portfolioSummary } = useFetch(() => portfolioAPI.getSummary());
  const { data: status } = useFetch(() => analyticsAPI.getProjectStatus());
  const { data: alertSummary } = useFetch(() => alertsAPI.list(1, 1));
  const { data: filterOptions } = useFetch(() => filtersAPI.getAll());

  if (error) {
    return <div style={{ padding: 24, textAlign: 'center', color: 'var(--risk-critical)' }}>Error: {error}</div>;
  }

  const projects = list?.projects || [];

  const CSV_COLUMNS = [
    { label: 'Project Name', get: r => r.project_name },
    { label: 'Ministry', get: r => r.ministry },
    { label: 'State', get: r => r.state },
    { label: 'Sector', get: r => r.sector },
    { label: 'Original Cost (Cr)', get: r => r.original_cost },
    { label: 'Revised Cost (Cr)', get: r => r.revised_cost },
    { label: 'Physical Progress (%)', get: r => r.physical_progress },
    { label: 'Risk Score', get: r => r.risk_score },
    { label: 'Risk Tier', get: r => r.risk_tier },
    { label: 'Last Updated', get: r => r.last_updated },
  ];

  const exportCsv = () => {
    downloadCsv(`paimana-projects-page${page}.csv`, CSV_COLUMNS, projects);
  };

  const exportAllCsv = async () => {
    setExporting(true);
    try {
      const PAGE_SIZE = 50;
      const total = list?.total || 0;
      const totalPages = Math.ceil(total / PAGE_SIZE);
      let allRows = [];
      for (let p = 1; p <= totalPages; p++) {
        const data = await projectsAPI.list(p, PAGE_SIZE, filters);
        allRows = allRows.concat(data.projects || []);
      }
      downloadCsv(`paimana-all-projects-${new Date().toISOString().slice(0,10)}.csv`, CSV_COLUMNS, allRows);
    } finally {
      setExporting(false);
    }
  };

  const totalPages = list ? Math.ceil(list.total / 10) : 1;
  const total = portfolioSummary?.total_projects || 0;
  const atRisk = portfolioSummary?.projects_at_risk || 0;
  const rapidlyDet = alertSummary?.summary?.rapidly_deteriorating || 0;
  const onTrack = status?.on_track?.count || 0;

  const stats = [
    { icon: 'layers', color: 'var(--brand-navy)', v: total.toLocaleString('en-IN'), l: 'Total Projects' },
    { icon: 'alert-triangle', color: 'var(--risk-critical)', v: atRisk.toLocaleString('en-IN'), l: `At Risk (${total ? (atRisk / total * 100).toFixed(1) : 0}%)` },
    { icon: 'alert-triangle', color: 'var(--risk-critical)', v: rapidlyDet.toLocaleString('en-IN'), l: `Rapidly Deteriorating (${total ? (rapidlyDet / total * 100).toFixed(1) : 0}%)` },
    { icon: 'check-circle-2', color: 'var(--risk-stable)', v: onTrack.toLocaleString('en-IN'), l: `On Track (${total ? (onTrack / total * 100).toFixed(1) : 0}%)` },
  ];

  const columns = [
    { key: 'project_name', label: 'Project Name', render: r => <span style={{ color: 'var(--brand-navy)', fontWeight: 500 }}>{r.project_name}</span> },
    { key: 'ministry', label: 'Ministry' },
    { key: 'state', label: 'State' },
    { key: 'original_cost', label: 'Original (₹Cr)', align: 'right', render: r => r.original_cost.toLocaleString('en-IN', { maximumFractionDigits: 0 }) },
    { key: 'revised_cost', label: 'Revised (₹Cr)', align: 'right', render: r => r.revised_cost.toLocaleString('en-IN', { maximumFractionDigits: 0 }) },
    { key: 'physical_progress', label: 'Progress', align: 'center', render: r => <ProgressBar value={r.physical_progress} showLabel /> },
    { key: 'risk_score', label: 'Risk Score', align: 'center', render: r => <b style={{ color: 'var(--brand-navy)' }}>{r.risk_score.toFixed(1)}</b> },
    { key: 'risk_tier', label: 'Status', align: 'center', render: r => <Badge tier={toBadgeTier(r.risk_tier)} /> },
    { key: 'action', label: 'Action', align: 'center', render: () => <span style={{ color: 'var(--info-blue)', fontSize: 11 }}>View</span> },
  ];

  const sortLabel = { risk_score: 'Risk Score', original_cost: 'Cost', physical_progress: 'Progress', project_name: 'Name' }[sortBy];

  return (
    <div style={{ display: 'flex', gap: 16 }}>
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 16, minWidth: 0 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Projects &gt;</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>Projects</div>
            <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>Browse, search and analyse infrastructure projects across all ministries and sectors</div>
          </div>
          <div style={{ display: 'flex', gap: 10 }}>
            <SearchInput placeholder="Search projects by name, ID, or keyword..." value={search} onChange={val => { setSearch(val); setPage(1); }} width={280} />
            <Button variant="outline" onClick={exportCsv} disabled={projects.length === 0}>
              Export Page
            </Button>
            <Button variant="primary" onClick={exportAllCsv} disabled={exporting || !list?.total}>
              {exporting ? 'Exporting…' : `Export All (${(list?.total || 0).toLocaleString('en-IN')})`}
            </Button>
          </div>
        </div>

        <div style={{ display: 'flex', gap: 20 }}>
          {stats.map(s => (
            <div key={s.l} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Icon name={s.icon} size={18} color={s.color} />
              <div style={{ display: 'flex', flexDirection: 'column' }}>
                <span style={{ fontSize: 22, fontWeight: 700, color: s.color }}>{s.v}</span>
                <span style={{ fontSize: 12, color: s.color }}>{s.l}</span>
              </div>
            </div>
          ))}
        </div>

        {state && (
          <div style={{
            display: 'flex', alignItems: 'center', gap: 10,
            background: 'var(--info-blue-bg)', border: '1px solid var(--info-blue)',
            borderRadius: 8, padding: '8px 14px', fontSize: 13,
          }}>
            <Icon name="map-pin" size={14} color="var(--info-blue)" />
            <span style={{ color: 'var(--brand-navy)', fontWeight: 600 }}>Filtered by state: {state}</span>
            <span
              style={{ marginLeft: 'auto', cursor: 'pointer', color: 'var(--info-blue)', fontSize: 12, fontWeight: 500 }}
              onClick={() => { setState(''); setPage(1); }}
            >
              ✕ Clear
            </span>
          </div>
        )}

        <Card bodyStyle={{ display: 'flex', gap: 12, alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <Select
            label="Ministry / Department"
            placeholder="All Ministries"
            options={filterOptions?.ministries || []}
            value={ministry}
            onChange={val => { setMinistry(val); setPage(1); }}
            width={200}
          />
          <Select
            label="Sector"
            placeholder="All Sectors"
            options={filterOptions?.sectors || []}
            value={sector}
            onChange={val => { setSector(val); setPage(1); }}
            width={180}
          />
          <Select
            label="State"
            placeholder="All States"
            options={filterOptions?.states || []}
            value={state}
            onChange={val => { setState(val); setPage(1); }}
            width={180}
          />
          {filterOptions?.cost_range && (
            <RangeSlider
              label="Project Cost Range (₹ Crore)"
              min={Math.floor(filterOptions.cost_range.min)}
              max={Math.ceil(filterOptions.cost_range.max)}
              defaultMin={Math.floor(filterOptions.cost_range.min)}
              defaultMax={Math.ceil(filterOptions.cost_range.max)}
              onChange={range => { setCostRange(range); setPage(1); }}
            />
          )}
          <Button variant="secondary" onClick={() => { setMinistry(''); setSector(''); setState(''); setCostRange(null); setSearch(''); setPage(1); }}>Reset</Button>
        </Card>

        <Card
          title={`All Projects (${(list?.total || 0).toLocaleString('en-IN')})`}
          action={(
            <span style={{ fontSize: 11, color: 'var(--text-muted)', cursor: 'pointer' }} onClick={() => setSortOrder(sortOrder === 'desc' ? 'asc' : 'desc')}>
              Sort by: {sortLabel} ({sortOrder === 'desc' ? 'High to Low' : 'Low to High'})
            </span>
          )}
        >
          {loading ? (
            <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>Loading...</div>
          ) : projects.length === 0 ? (
            <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)' }}>No projects found</div>
          ) : (
            <>
              <Table
                selectedRow={projects.findIndex(p => p.uid === selectedUid)}
                onRowClick={r => { setSelectedUid(r.uid); setDrawerTab('Overview'); }}
                columns={columns}
                rows={projects}
              />
              <div style={{ marginTop: 14 }}>
                <Pagination page={page} totalPages={totalPages} totalRows={list?.total || 0} rowsPerPage={10} onPageChange={setPage} />
              </div>
            </>
          )}
        </Card>
      </div>

      {selectedUid && (
        <div style={{ width: 320, flexShrink: 0, background: '#fff', boxShadow: 'var(--shadow-drawer)', borderRadius: 12, padding: 20, height: 'fit-content' }}>
          {!detail ? (
            <div style={{ color: 'var(--text-secondary)' }}>Loading...</div>
          ) : (
            <>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <div>
                  <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--brand-navy)' }}>{detail.project_name}</div>
                  <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{detail.ministry}</div>
                  <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{detail.sector} | {detail.state}</div>
                </div>
                <span style={{ color: 'var(--text-disabled)', cursor: 'pointer' }} onClick={() => setSelectedUid(null)}>✕</span>
              </div>
              <Badge tier={toBadgeTier(detail.risk_tier)} label={`${detail.risk_tier} Risk`} style={{ marginTop: 10 }} />

              <div style={{ marginTop: 14 }}>
                <Tabs items={['Overview', 'Risk & Predictions', 'Key Details']} active={drawerTab} onChange={setDrawerTab} />
              </div>

              <div style={{ marginTop: 14, display: 'flex', flexDirection: 'column', gap: 14 }}>
                {drawerTab === 'Overview' && (
                  <>
                    <div>
                      <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--risk-critical)' }}>{detail.risk_score.toFixed(1)} / 100</div>
                      <div style={{ fontSize: 11, color: detail.risk_score_delta_1m >= 0 ? 'var(--risk-critical)' : 'var(--risk-stable)' }}>
                        {detail.risk_score_delta_1m >= 0 ? '↑' : '↓'} {Math.abs(detail.risk_score_delta_1m).toFixed(1)} (vs last month)
                      </div>
                    </div>
                    <div>
                      <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--brand-navy)' }}>{detail.physical_progress.toFixed(0)}%</div>
                      <ProgressBar value={detail.physical_progress} width={260} />
                    </div>
                    <div style={{ display: 'flex', gap: 16 }}>
                      <div>
                        <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>Original Cost</div>
                        <div style={{ fontSize: 13, fontWeight: 600 }}>₹ {detail.original_cost.toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr</div>
                      </div>
                      <div>
                        <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>Revised Cost</div>
                        <div style={{ fontSize: 13, fontWeight: 600 }}>₹ {detail.revised_cost.toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr</div>
                      </div>
                    </div>
                    <div><Badge tier={toBadgeTier(detail.risk_tier)} label={detail.status} /></div>
                  </>
                )}

                {drawerTab === 'Risk & Predictions' && (
                  <>
                    <div>
                      <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--brand-navy)', marginBottom: 4 }}>Slippage Probability</div>
                      <div style={{ fontSize: 20, fontWeight: 700, color: 'var(--risk-critical)' }}>{(detail.slip_prob * 100).toFixed(0)}%</div>
                      <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Predicted additional delay: {detail.slip_months_pred} months</div>
                    </div>
                    <div>
                      <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--brand-navy)', marginBottom: 4 }}>Cost Escalation Probability</div>
                      <div style={{ fontSize: 20, fontWeight: 700, color: 'var(--risk-elevated)' }}>{(detail.cost_prob * 100).toFixed(0)}%</div>
                      <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                        Predicted cost (p50 / p90): ₹{detail.cost_q50_pred.toLocaleString('en-IN', { maximumFractionDigits: 0 })} / ₹{detail.cost_q90_pred.toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr
                      </div>
                    </div>
                    {history?.months?.length > 0 && (
                      <div>
                        <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--brand-navy)', marginBottom: 6 }}>Risk Score History</div>
                        <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                          {history.months.length} months tracked, latest: {history.risk_score[history.risk_score.length - 1]?.toFixed(1)}
                        </div>
                      </div>
                    )}
                  </>
                )}

                {drawerTab === 'Key Details' && (
                  <>
                    <div><span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Agency: </span><span style={{ fontSize: 12, fontWeight: 600 }}>{detail.agency}</span></div>
                    <div><span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Approval Date: </span><span style={{ fontSize: 12, fontWeight: 600 }}>{detail.approval_date}</span></div>
                    <div><span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Start Date: </span><span style={{ fontSize: 12, fontWeight: 600 }}>{detail.start_date}</span></div>
                    <div><span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Original Completion: </span><span style={{ fontSize: 12, fontWeight: 600 }}>{detail.orig_doc}</span></div>
                    <div><span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Revised Completion: </span><span style={{ fontSize: 12, fontWeight: 600 }}>{detail.revised_doc}</span></div>
                    <div><span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Expenditure: </span><span style={{ fontSize: 12, fontWeight: 600 }}>₹ {detail.expenditure.toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr</span></div>
                  </>
                )}

                {detail.key_risk_drivers?.length > 0 && (
                  <div>
                    <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--brand-navy)', marginBottom: 6 }}>Key Risk Drivers</div>
                    <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: 'var(--text-body)', display: 'flex', flexDirection: 'column', gap: 4 }}>
                      {detail.key_risk_drivers.map(d => <li key={d.feature}>{d.label}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
