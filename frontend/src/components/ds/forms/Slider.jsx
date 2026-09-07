import React from 'react';

export function Slider({ label, value, valueLabel, min = 0, max = 100, onChange, fillColor = 'var(--info-blue)' }) {
  const pct = ((value - min) / (max - min)) * 100;
  return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 6 } },
    React.createElement('div', { style: { display: 'flex', justifyContent: 'space-between' } },
      React.createElement('span', { style: { fontFamily: 'var(--font-sans)', fontSize: 12, fontWeight: 500, color: 'var(--text-body)' } }, label),
      React.createElement('span', { style: { fontFamily: 'var(--font-sans)', fontSize: 12, fontWeight: 600, color: 'var(--risk-stable)' } }, valueLabel)),
    React.createElement('input', {
      type: 'range', min, max, value, onChange: e => onChange && onChange(Number(e.target.value)),
      style: {
        width: '100%', height: 4, borderRadius: 2, appearance: 'none',
        background: `linear-gradient(90deg, ${fillColor} ${pct}%, var(--border-light) ${pct}%)`,
        accentColor: fillColor,
      },
    }));
}

export function RangeSlider({ label = 'Project Cost Range (\u20B9 Crore)', min = 150, max = 500000, defaultMin = 150, defaultMax = 500000, onChange }) {
  const [lo, setLo] = React.useState(defaultMin);
  const [hi, setHi] = React.useState(defaultMax);
  const pct = v => ((v - min) / (max - min)) * 100;
  const setLoSafe = v => { const nv = Math.min(Number(v), hi - 1); setLo(nv); onChange && onChange([nv, hi]); };
  const setHiSafe = v => { const nv = Math.max(Number(v), lo + 1); setHi(nv); onChange && onChange([lo, nv]); };
  const css = '.pm-range{-webkit-appearance:none;appearance:none;background:transparent;pointer-events:none;position:absolute;top:0;left:0;width:100%;height:100%;margin:0}.pm-range::-webkit-slider-thumb{-webkit-appearance:none;pointer-events:auto;width:16px;height:16px;border-radius:50%;background:var(--brand-navy);border:2px solid #fff;box-shadow:0 1px 3px rgba(0,0,0,.35);cursor:pointer;margin-top:-6px}.pm-range::-moz-range-thumb{pointer-events:auto;width:16px;height:16px;border-radius:50%;background:var(--brand-navy);border:2px solid #fff;cursor:pointer}.pm-range::-moz-range-track{background:transparent}';
  return React.createElement('div', { style: { display: 'flex', flexDirection: 'column', gap: 6, minWidth: 220 } },
    React.createElement('style', null, css),
    React.createElement('span', { style: { fontFamily: 'var(--font-sans)', fontSize: 11, fontWeight: 600, color: 'var(--text-body)' } }, label),
    React.createElement('div', { style: { position: 'relative', height: 16, display: 'flex', alignItems: 'center' } },
      React.createElement('div', { style: { position: 'absolute', left: 0, right: 0, height: 4, borderRadius: 2, background: 'var(--border-default)' } }),
      React.createElement('div', { style: { position: 'absolute', height: 4, borderRadius: 2, background: 'var(--brand-navy)', left: `${pct(lo)}%`, right: `${100 - pct(hi)}%` } }),
      React.createElement('input', { type: 'range', className: 'pm-range', min, max, value: lo, onChange: e => setLoSafe(e.target.value) }),
      React.createElement('input', { type: 'range', className: 'pm-range', min, max, value: hi, onChange: e => setHiSafe(e.target.value) })),
    React.createElement('div', { style: { display: 'flex', justifyContent: 'space-between', fontSize: 10, color: 'var(--text-muted)' } },
      React.createElement('span', null, `\u20B9${lo.toLocaleString('en-IN')} Cr`),
      React.createElement('span', null, `\u20B9${hi.toLocaleString('en-IN')}${hi >= max ? '+' : ''} Cr`)));
}
