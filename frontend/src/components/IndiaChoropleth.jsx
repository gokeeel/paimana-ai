import React, { useMemo, useRef, useCallback } from 'react';
import * as d3 from 'd3-geo';
import geojson from '../data/indiaStates.json';

const COLOR_STEPS = ['#e3eaf5', '#99b3d6', '#5580b8', '#224f9a', '#0d2557'];
const HOVER_COLOR = '#f59e0b';

function getColor(count, maxCount) {
  if (!count || maxCount === 0) return '#eceff1';
  const idx = Math.min(
    Math.floor((count / maxCount) * (COLOR_STEPS.length - 1)),
    COLOR_STEPS.length - 1
  );
  return COLOR_STEPS[idx];
}

/**
 * IndiaChoropleth — optimised: zero state on mouse events, all paths pre-computed.
 *
 * Props:
 *   mapData       [{ state, count }]
 *   width / height
 *   onStateClick  (stateName) => void
 */
export default function IndiaChoropleth({ mapData = [], width = 480, height = 400, onStateClick }) {
  const svgRef = useRef(null);
  const tooltipRef = useRef(null);
  const hoveredPathRef = useRef(null); // DOM reference to currently-hovered path

  // ── 1. Build lookup once when mapData changes ──────────────────────────────
  const { countByState, maxCount } = useMemo(() => {
    const countByState = {};
    for (const { state, count } of mapData) countByState[state] = count;
    const maxCount = Math.max(...Object.values(countByState), 1);
    return { countByState, maxCount };
  }, [mapData]);

  // ── 2. Pre-compute every path string + fill once ───────────────────────────
  const paths = useMemo(() => {
    const projection = d3.geoMercator().fitSize([width, height], geojson);
    const pathGen = d3.geoPath().projection(projection);
    return geojson.features
      .map((feature) => {
        const d = pathGen(feature);
        if (!d) return null;
        const stateName = feature.properties.st_nm;
        const count = countByState[stateName] ?? 0;
        return { stateName, d, count, fill: getColor(count, maxCount) };
      })
      .filter(Boolean);
  }, [width, height, countByState, maxCount]);

  // ── 3. Mouse handlers — direct DOM, zero React state ──────────────────────
  const handleMouseEnter = useCallback((e, stateName, count) => {
    // Highlight the path directly via DOM
    if (hoveredPathRef.current) {
      hoveredPathRef.current.setAttribute('fill', hoveredPathRef.current.dataset.fill);
    }
    const path = e.currentTarget;
    path.setAttribute('fill', HOVER_COLOR);
    hoveredPathRef.current = path;

    // Position + show tooltip
    const tip = tooltipRef.current;
    if (!tip) return;
    const rect = svgRef.current.getBoundingClientRect();
    tip.style.left = `${e.clientX - rect.left + 14}px`;
    tip.style.top  = `${e.clientY - rect.top  - 10}px`;
    tip.innerHTML  = `<strong>${stateName}</strong><br/>${count} project${count !== 1 ? 's' : ''}${onStateClick ? '<span style="display:block;font-size:10px;opacity:.7;margin-top:2px">Click to view projects</span>' : ''}`;
    tip.style.display = 'block';
  }, [onStateClick]);

  const handleMouseMove = useCallback((e) => {
    const tip = tooltipRef.current;
    if (!tip || tip.style.display === 'none') return;
    const rect = svgRef.current.getBoundingClientRect();
    tip.style.left = `${e.clientX - rect.left + 14}px`;
    tip.style.top  = `${e.clientY - rect.top  - 10}px`;
  }, []);

  const handleMouseLeave = useCallback((e) => {
    // Restore original fill
    const path = e.currentTarget;
    path.setAttribute('fill', path.dataset.fill);
    hoveredPathRef.current = null;
    // Hide tooltip
    if (tooltipRef.current) tooltipRef.current.style.display = 'none';
  }, []);

  const handleClick = useCallback((stateName) => {
    if (onStateClick) onStateClick(stateName);
  }, [onStateClick]);

  return (
    <div style={{ position: 'relative', width, height }}>
      <svg ref={svgRef} width={width} height={height} style={{ display: 'block' }}>
        {paths.map(({ stateName, d, fill }) => (
          <path
            key={stateName}
            d={d}
            fill={fill}
            data-fill={fill}        /* used by mouse handlers to restore color */
            stroke="#ffffff"
            strokeWidth={0.8}
            style={{ cursor: onStateClick ? 'pointer' : 'default' }}
            onMouseEnter={(e) => handleMouseEnter(e, stateName, countByState[stateName] ?? 0)}
            onMouseMove={handleMouseMove}
            onMouseLeave={handleMouseLeave}
            onClick={() => handleClick(stateName)}
          />
        ))}
      </svg>

      {/* Tooltip — rendered once, shown/hidden via display style, no React re-renders */}
      <div
        ref={tooltipRef}
        style={{
          display: 'none',
          position: 'absolute',
          pointerEvents: 'none',
          background: 'rgba(13,37,87,0.88)',
          color: '#fff',
          padding: '5px 10px',
          borderRadius: 6,
          fontSize: 11,
          whiteSpace: 'nowrap',
          zIndex: 10,
        }}
      />

      {/* Legend */}
      <div style={{
        position: 'absolute', bottom: 8, right: 8,
        display: 'flex', flexDirection: 'column', gap: 3,
        fontSize: 10, color: 'var(--text-secondary)',
      }}>
        {[...COLOR_STEPS].reverse().map((color, i) => (
          <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
            <div style={{ width: 12, height: 12, background: color, border: '1px solid #ccc', borderRadius: 2 }} />
            <span>{i === 0 ? 'High' : i === COLOR_STEPS.length - 1 ? 'Low' : ''}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
