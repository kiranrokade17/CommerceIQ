import { useState } from 'react'
import brazil from '../assets/brazil.json'
import { fmt, states, label } from '../utils/metrics'
import { More, Panel } from './Visuals'

// IBGE federation unit codes, projected to a common equirectangular SVG view.
const codes = {
  11: 'RO',
  12: 'AC',
  13: 'AM',
  14: 'RR',
  15: 'PA',
  16: 'AP',
  17: 'TO',
  21: 'MA',
  22: 'PI',
  23: 'CE',
  24: 'RN',
  25: 'PB',
  26: 'PE',
  27: 'AL',
  28: 'SE',
  29: 'BA',
  31: 'MG',
  32: 'ES',
  33: 'RJ',
  35: 'SP',
  41: 'PR',
  42: 'SC',
  43: 'RS',
  50: 'MS',
  51: 'MT',
  52: 'GO',
  53: 'DF',
}
const paths = brazil.features.map(({ properties, geometry }) => {
  const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates
  const path = polygons
    .flat()
    .map(
      (ring) =>
        'M' +
        ring.map(([x, y]) => [(x + 74) * 10, (5.5 - y) * 10].map((n) => n.toFixed(1)).join(',')).join('L') +
        'Z',
    )
    .join(' ')
  return { code: codes[properties.codarea], path }
})
export default function Geography({ data, go, apply, full = false }) {
  const [field, setField] = useState('gmv')
  const [hover, setHover] = useState('')
  const list = data.filter((x) => x[field] != null).sort((a, b) => b[field] - a[field])
  const max = list[0]?.[field] || 1
  const current = list.find((x) => x.state === hover)
  return (
    <Panel
      title={full ? 'Brazil by state' : 'Sales by state'}
      className={full ? 'map-panel geography' : 'map-panel'}
      action={
        full ? (
          <select
            className="interval"
            aria-label="Map measure"
            value={field}
            onChange={(e) => setField(e.target.value)}
          >
            {['gmv', 'orders', 'customers', 'on_time_pct', 'days', 'rating'].map((k) => (
              <option value={k} key={k}>
                {label(k)}
              </option>
            ))}
          </select>
        ) : (
          <More go={go} to="geography" text="Explore" />
        )
      }
    >
      <div className="geo">
        <div className="map">
          <svg viewBox="-2 -2 412 403" aria-label="Brazilian states" onMouseLeave={() => setHover('')}>
            {paths.map(({ code, path }) => {
              const x = list.find((row) => row.state === code)
              return (
                <path
                  key={code}
                  d={path}
                  fill={hover === code ? 'var(--chart-cyan)' : x ? 'var(--map)' : 'var(--line)'}
                  fillOpacity={hover === code || !x ? 1 : 0.17 + 0.83 * Math.sqrt(x[field] / max)}
                  stroke="var(--panel)"
                  strokeWidth={1.7}
                  fillRule="evenodd"
                  tabIndex={0}
                  role="button"
                  aria-label={states[code] + ' ' + fmt(field, x?.[field])}
                  onMouseEnter={() => setHover(code)}
                  onFocus={() => setHover(code)}
                  onBlur={() => setHover('')}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') apply({ state: code })
                  }}
                  onClick={() => apply({ state: code })}
                >
                  <title>
                    {states[code]} · {fmt(field, x?.[field])}
                  </title>
                </path>
              )
            })}
          </svg>
          <div className="map-caption">
            {hover ? (
              states[hover] + ' · ' + fmt(field, current?.[field])
            ) : (
              <>
                <span>Low</span>
                <div />
                <span>High</span>
              </>
            )}
          </div>
        </div>
        <div className="map-list">
          {list.slice(0, full ? 9 : 5).map((x) => (
            <button
              key={x.state}
              onClick={() => apply({ state: x.state })}
              onMouseEnter={() => setHover(x.state)}
              onMouseLeave={() => setHover('')}
            >
              <div className="row-between">
                <span>{states[x.state] || x.state}</span>
                <b>{fmt(field, x[field], true)}</b>
              </div>
              <div className="bar-track">
                <div style={{ width: (100 * x[field]) / max + '%' }} />
              </div>
            </button>
          ))}
          {!list.length && <p className="muted">No eligible locations.</p>}
        </div>
      </div>
      {full && (
        <p className="caption">
          Recorded customer state · Boundaries by{' '}
          <a
            href="https://servicodados.ibge.gov.br/api/docs/malhas?versao=3"
            target="_blank"
            rel="noreferrer"
          >
            IBGE
          </a>
        </p>
      )}
    </Panel>
  )
}
