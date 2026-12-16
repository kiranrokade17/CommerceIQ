import { useId, useState } from 'react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  Banknote,
  Box,
  CheckCircle2,
  CircleHelp,
  Clock3,
  CreditCard,
  DollarSign,
  PackageCheck,
  Percent,
  ReceiptText,
  ShoppingCart,
  Star,
  Truck,
  Users,
} from 'lucide-react'
import {
  definitions,
  fmt,
  humanDate,
  label,
  money,
  number,
  palette,
  periodText,
  short,
  titleCase,
} from '../utils/metrics'
import { Modal } from '../components/Controls'

const icons = {
  gmv: DollarSign,
  orders: ShoppingCart,
  customers: Users,
  aov: ReceiptText,
  payment: CreditCard,
  on_time_pct: PackageCheck,
  rating: Star,
  days: Clock3,
  units: Box,
  freight: Truck,
  delivered: CheckCircle2,
  cancellation_pct: Percent,
  score: Star,
  monetary: Banknote,
}
const colors = ['#594ae9', '#079db4', '#9160dc', '#e68a2f']
const negative = [
  'cancellation_pct',
  'late_pct',
  'days',
  'median_days',
  'late',
  'low_pct',
  'delay_days',
  'dispatch_hours',
  'approval_hours',
]

export function Empty({ text = 'No eligible records for this measure.' }) {
  return <div className="blank">{text}</div>
}

export function Panel({ title, subtitle, action, children, className = '' }) {
  return (
    <section className={'panel ' + className}>
      <div className="panel-title">
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  )
}

export function More({ to, go, text = 'View all' }) {
  return (
    <button className="link-action" onClick={() => go(to)}>
      {text}
      <ArrowRight size={14} />
    </button>
  )
}

function Spark({ data, field, color }) {
  const id = useId()
  if (data.filter((d) => d[field] != null).length < 2) return null
  return (
    <div className="spark" aria-hidden="true">
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <AreaChart data={data} margin={{ top: 4, left: 1, right: 1, bottom: 1 }}>
          <defs>
            <linearGradient id={id} x1="0" x2="0" y1="0" y2="1">
              <stop offset="0" stopColor={color} stopOpacity=".25" />
              <stop offset="1" stopColor={color} stopOpacity=".01" />
            </linearGradient>
          </defs>
          <YAxis hide domain={['dataMin', 'dataMax']} />
          <Area
            type="monotone"
            isAnimationActive={false}
            dataKey={field}
            stroke={color}
            strokeWidth={1.8}
            fill={'url(#' + id + ')'}
            dot={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

function difference(field, value, prior) {
  if (prior == null || value == null) return null
  if (field.endsWith('_pct')) return value - prior
  return prior ? (value / prior - 1) * 100 : null
}

function Metric({ field, summary, previous, trend, index, details }) {
  const [show, setShow] = useState(false)
  const Icon = icons[field] || [Users, Percent, CheckCircle2, Clock3][index % 4]
  const value = summary[field],
    prior = previous?.[field]
  const rate = field.endsWith('_pct')
  const delta = difference(field, value, prior)
  const color = colors[index % 4],
    up = delta > 0
  const Direction = up ? ArrowUpRight : delta < 0 ? ArrowDownRight : ArrowRight
  const explanation = definitions[field]?.[1]
  return (
    <section className="metric panel" style={{ '--metric-color': color }}>
      <div className="metric-head">
        <span className="metric-icon">
          <Icon size={17} strokeWidth={2.1} />
        </span>
        <h3 title={definitions[field]?.[0]}>{field === 'gmv' ? 'GMV' : label(field)}</h3>
        {explanation && (
          <button
            className="explain"
            aria-label={'About ' + label(field)}
            title={explanation}
            onClick={() => setShow(true)}
          >
            <CircleHelp size={14} />
          </button>
        )}
      </div>
      <div className="metric-val" data-metric={field} title={fmt(field, value)}>
        {fmt(field, value, true)}
      </div>
      <div className="metric-meta">
        {delta != null ? (
          <>
            <span
              className={
                'delta ' + (delta === 0 ? 'flat' : up !== negative.includes(field) ? 'gain' : 'loss')
              }
            >
              <Direction size={13} />
              {number(Math.abs(delta), 1)}
              {rate ? ' pp' : '%'}
            </span>
            <span className="prior-label">vs prior</span>
          </>
        ) : (
          <span>{details || 'No comparison'}</span>
        )}
      </div>
      <Spark field={field} color={color} data={trend.filter((row) => row.complete)} />
      {show && (
        <Modal title={definitions[field][0]} close={() => setShow(false)}>
          <p>{explanation}</p>
          <div className="fact-line">
            <span>Current selection</span>
            <b>{fmt(field, value)}</b>
          </div>
          {prior != null && (
            <div className="fact-line">
              <span>Previous period</span>
              <b>{fmt(field, prior)}</b>
            </div>
          )}
        </Modal>
      )}
    </section>
  )
}

export function Metrics({ fields, report, extra = {} }) {
  return (
    <div className="metric-grid">
      {fields.map((field, i) => (
        <Metric
          field={field}
          index={i}
          key={field}
          summary={{ ...report.summary, ...extra }}
          trend={report.trend}
          previous={report.previous}
          details={field in extra ? 'Selected period' : null}
        />
      ))}
    </div>
  )
}

export function Facts({ fields, data, previous }) {
  return (
    <section className="panel facts">
      {fields.map((field) => {
        const change = difference(field, data[field], previous?.[field])
        return (
          <div key={field} title={definitions[field]?.[1]}>
            <span>{label(field)}</span>
            <strong title={fmt(field, data[field])}>{fmt(field, data[field], true)}</strong>
            {previous && (
              <span>
                {change == null
                  ? 'No comparison'
                  : (change > 0 ? '+' : '') +
                    number(change, 1) +
                    (field.endsWith('_pct') ? ' pp' : '%') +
                    ' vs prior'}
              </span>
            )}
          </div>
        )
      })}
    </section>
  )
}

function Hover({ active, payload, grain }) {
  if (!active || !payload?.length) return null
  const row = payload[0].payload
  return (
    <div className="chart-tooltip">
      <strong>
        {grain === 'month' ? periodText(row.period, grain) : humanDate(row.period)}
        {!row.complete ? ' · Partial' : ''}
      </strong>
      {payload.map((x) => (
        <div className="fact-line" key={x.dataKey}>
          <span>
            <i style={{ background: x.stroke }} />
            {label(x.dataKey)}
          </span>
          <b>{fmt(x.dataKey, x.value)}</b>
        </div>
      ))}
    </div>
  )
}

export function Trend({ data, fields, title, grain, apply, compact = false }) {
  const id = useId()
  const [hidden, setHidden] = useState([])
  const [partials, setPartials] = useState(false)
  const full = data.filter((x) => x.complete)
  const toggleable = full.length > 1 && full.length < data.length
  const displayed = toggleable && !partials ? full : data
  const visible = fields.filter((x) => !hidden.includes(x))
  const colors = ['var(--chart-purple)', 'var(--chart-cyan)', '#ec9f33']
  const unit = visible[0]
  const axis = (v) =>
    money.includes(unit) ? 'R$' + short(v) : unit.endsWith('_pct') ? short(v) + '%' : short(v)
  return (
    <Panel
      title={title}
      className={'trend-panel ' + (compact ? 'compact' : '')}
      action={
        apply && (
          <select
            className="interval"
            aria-label="Chart interval"
            value={grain}
            onChange={(e) => apply({ grain: e.target.value })}
          >
            <option value="day">Daily</option>
            <option value="week">Weekly</option>
            <option value="month">Monthly</option>
          </select>
        )
      }
    >
      <div className="legend">
        {fields.map((field, i) => (
          <button
            key={field}
            aria-pressed={!hidden.includes(field)}
            onClick={() =>
              setHidden(
                hidden.includes(field)
                  ? hidden.filter((k) => k !== field)
                  : visible.length > 1
                    ? [...hidden, field]
                    : hidden,
              )
            }
          >
            <i style={{ background: colors[i] }} />
            {label(field)}
          </button>
        ))}
        {toggleable && (
          <label className="partial">
            <input type="checkbox" checked={partials} onChange={(e) => setPartials(e.target.checked)} />
            Include partial {grain}s
          </label>
        )}
      </div>
      {!displayed.some((row) => visible.some((f) => row[f] != null)) ? (
        <Empty />
      ) : (
        <div className="plot" role="img" aria-label={title + ' by ' + grain}>
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <AreaChart data={displayed} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
              <defs>
                {fields.map((field, i) => (
                  <linearGradient key={field} id={id + i} x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0" stopColor={colors[i]} stopOpacity={i ? 0.08 : 0.22} />
                    <stop offset="1" stopColor={colors[i]} stopOpacity={0.01} />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid vertical={false} stroke="var(--line)" strokeDasharray="4 4" />
              <XAxis
                axisLine={false}
                tickLine={false}
                tickMargin={12}
                minTickGap={29}
                height={35}
                tick={{ fontSize: 11, fill: 'var(--muted)' }}
                dataKey="period"
                tickFormatter={(v) => periodText(v, grain)}
              />
              <YAxis
                axisLine={false}
                width={money.includes(unit) ? 76 : 55}
                tickLine={false}
                tickMargin={8}
                tickCount={6}
                tick={{ fontSize: 11, fill: 'var(--muted)' }}
                domain={
                  unit === 'rating'
                    ? [1, 5]
                    : unit.endsWith('_pct')
                      ? [(v) => Math.max(0, Math.floor(v / 10) * 10 - 10), 100]
                      : ['auto', 'auto']
                }
                tickFormatter={axis}
              />
              <Tooltip
                content={<Hover grain={grain} />}
                cursor={{ stroke: 'var(--muted)', strokeDasharray: '3 3' }}
              />
              {fields.map((field, i) =>
                hidden.includes(field) ? null : (
                  <Area
                    key={field}
                    dataKey={field}
                    type="monotone"
                    strokeWidth={2.5}
                    stroke={colors[i]}
                    fill={'url(#' + id + i + ')'}
                    isAnimationActive={false}
                    activeDot={{ r: 4, stroke: 'var(--panel)', strokeWidth: 2 }}
                    dot={displayed.filter((x) => x[field] != null).length === 1}
                  />
                ),
              )}
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </Panel>
  )
}

export function CategoryRing({ categories, go, apply }) {
  const [hover, setHover] = useState(null)
  const available = categories.filter((x) => x.gmv > 0)
  const total = available.reduce((sum, x) => sum + x.gmv, 0)
  const slices = available.slice(0, 5)
  if (available.length > 5)
    slices.push({ category: 'Other', gmv: available.slice(5).reduce((s, x) => s + x.gmv, 0) })
  const colors = slices.map((s, i) => ({ ...s, fill: palette[i] }))
  const click = (entry) => (entry.category_key ? apply({ category: entry.category_key }) : go('products'))
  const active = slices[hover]
  return (
    <Panel title="GMV by category" className="ring-panel" action={<More to="products" go={go} />}>
      {!total ? (
        <Empty />
      ) : (
        <>
          <div className="category-ring" onMouseLeave={() => setHover(null)}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={colors}
                  dataKey="gmv"
                  nameKey="category"
                  innerRadius="73%"
                  outerRadius="97%"
                  stroke="var(--panel)"
                  strokeWidth={2.5}
                  startAngle={90}
                  endAngle={-270}
                  isAnimationActive={false}
                  onMouseEnter={(_, i) => setHover(i)}
                  onClick={click}
                  style={{ cursor: 'pointer' }}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="ring-label">
              <span>{active ? titleCase(active.category) : 'Total GMV'}</span>
              <b>{fmt('gmv', active?.gmv ?? total, true)}</b>
            </div>
          </div>
          <div className="ring-key">
            {slices.map((x, i) => (
              <button
                key={x.category}
                onMouseEnter={() => setHover(i)}
                onMouseLeave={() => setHover(null)}
                onClick={() => click(x)}
                title={titleCase(x.category) + ' · ' + fmt('gmv', x.gmv)}
              >
                <i style={{ background: palette[i] }} />
                <span>{titleCase(x.category)}</span>
                <b>{number((100 * x.gmv) / total, 1)}%</b>
              </button>
            ))}
          </div>
        </>
      )}
    </Panel>
  )
}

export function Bars({ title, data, field, name, subtitle, action, onPick, limit = 8, colors = false }) {
  const max = Math.max(...data.map((x) => x[field] ?? 0), 0)
  return (
    <Panel title={title} subtitle={subtitle} action={action}>
      {!data.length ? (
        <Empty />
      ) : (
        <div className="bars">
          {data.slice(0, limit).map((x, i) => {
            const text = typeof name === 'function' ? name(x) : titleCase(x[name])
            const Tag = onPick ? 'button' : 'div'
            return (
              <Tag
                key={i}
                title={text + ' · ' + fmt(field, x[field])}
                onClick={onPick ? () => onPick(x) : undefined}
                className="bar-row"
              >
                <span>{text}</span>
                <div className="bar-track">
                  <div
                    style={{
                      width: (max ? (100 * x[field]) / max : 0) + '%',
                      background: colors ? palette[i % palette.length] : undefined,
                    }}
                  />
                </div>
                <strong>{fmt(field, x[field], true)}</strong>
              </Tag>
            )
          })}
        </div>
      )}
    </Panel>
  )
}

export function Status({ data, apply }) {
  const total = data.reduce((s, x) => s + x.orders, 0)
  const dots = ['#12ae8a', '#6694f6', '#ef9560', '#9e7fec', '#ed678e', '#36b1c4', '#86b765', '#b4c0d6']
  return (
    <Panel title="Order status" subtitle="All selected orders">
      <div className="stack">
        {data.map((x, i) => (
          <div key={x.status} style={{ width: (100 * x.orders) / total + '%', background: dots[i] }} />
        ))}
      </div>
      {data.map((x, i) => (
        <button className="status-line" key={x.status} onClick={() => apply({ status: x.status })}>
          <i style={{ background: dots[i] }} />
          {titleCase(x.status)}
          <b>{number(x.orders)}</b>
          <span>{number((100 * x.orders) / total, 2)}%</span>
        </button>
      ))}
    </Panel>
  )
}
