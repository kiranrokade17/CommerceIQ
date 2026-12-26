import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import axios from 'axios'
import { LineChart, Line, Tooltip, CartesianGrid, ResponsiveContainer, XAxis, YAxis } from 'recharts'
import { Toolbar, Chips } from '../components/Controls'
import { Loading, Failure } from './Analytics'
import Table, { display } from '../components/AnalysisTable'
import { Panel, Empty } from '../charts/Visuals'
import { rangeText, titleCase, fmt, short } from '../utils/metrics'

export function Picker({ name, value, set, options }) {
  return (
    <label className="pick">
      {name}
      <select value={value} onChange={(e) => set(e.target.value)}>
        {options.map((x) => (
          <option key={x} value={x}>
            {['gmv', 'pdf', 'csv', 'xlsx'].includes(x) ? x.toUpperCase() : titleCase(x)}
          </option>
        ))}
      </select>
    </label>
  )
}
function Comparison({ data }) {
  const w = data.window
  return (
    <div className="notice">
      {rangeText(w.start, w.end)} vs {rangeText(w.prior_start, w.prior_end)} · {display(data.orders)} vs{' '}
      {display(data.prior_orders)} orders. Historical associations cannot establish cause.
    </div>
  )
}
function Diagnosis({ data, apply }) {
  const [dim, set] = useState('category')
  const rows = data.groups[dim]
  const steps = rows.map((x, index) => {
    const from = rows.slice(0, index).reduce((total, row) => total + row.change, data.previous)
    return { ...x, from, to: from + x.change }
  })
  const min = Math.min(...steps.map((x) => Math.min(x.from, x.to))),
    span = Math.max(...steps.map((x) => Math.max(x.from, x.to))) - min || 1
  const pick = (x) => apply({ [dim]: x.key })
  return (
    <>
      <Comparison data={data} />
      <div className="duo wide">
        <Panel
          title="GMV waterfall"
          action={<Picker name="Group" value={dim} set={set} options={Object.keys(data.groups)} />}
        >
          <div className="row-between muted">
            <span>Prior {fmt('gmv', data.previous)}</span>
            <span>Current {fmt('gmv', data.current)}</span>
          </div>
          <div className="bridge">
            {steps.map((x) => (
              <button
                key={x.label}
                disabled={!x.key}
                onClick={() => pick(x)}
                title={x.label + ' · ' + fmt('gmv', x.change)}
              >
                <span>{titleCase(x.label)}</span>
                <div>
                  <i
                    style={{
                      left: (100 * (Math.min(x.from, x.to) - min)) / span + '%',
                      width: (100 * Math.abs(x.change)) / span + '%',
                      background: x.change < 0 ? '#dc6378' : '#0ca884',
                    }}
                  />
                </div>
                <b>
                  {x.change > 0 ? '+' : ''}
                  {short(x.change)}
                </b>
              </button>
            ))}
          </div>
        </Panel>
        <Panel title="GMV decomposition">
          <div className="prose">
            <h2>{fmt('gmv', data.change)} change</h2>
            <div className="branches">
              <div>
                Order volume <b>{fmt('gmv', data.volume)}</b>
              </div>
              <div>
                Basket size <b>{fmt('gmv', data.basket)}</b>
              </div>
            </div>
            <p>
              Volume uses the change in priced orders at prior average value. Basket size uses the change in
              average value at current volume.
            </p>
            <p>
              Start with {titleCase(rows[0].label)}. Compare its basket mix and order counts before
              adjusting promotions. Select a named contributor to narrow the analysis.
            </p>
            <p>
              Each dimension explains the same change. Groups are ranked by absolute impact. One order may
              appear in multiple groups.
            </p>
          </div>
        </Panel>
      </div>
      <Table
        title="Contribution evidence · BRL"
        rows={rows}
        columns={['label', 'previous', 'current', 'change', 'prior_orders', 'orders']}
        select={pick}
      />
    </>
  )
}

function ForecastView({ data }) {
  const units = data.target === 'gmv' ? 'BRL' : 'orders'
  return (
    <>
      <div className="notice">
        Historical demonstration · {data.days} covered days from {rangeText(data.start, data.end)}. This
        projection describes the historical series only.
      </div>
      <Panel
        title={data.model + ' · ' + data.horizon + ' days'}
        subtitle={
          'Last test window and projected daily ' + units + ' · indigo actual, amber test, cyan forecast'
        }
      >
        <div className="forecast-chart">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data.series} margin={{ right: 16, top: 10 }}>
              <XAxis dataKey="date" tickFormatter={(s) => s.slice(5)} minTickGap={30} />
              <YAxis tickFormatter={short} />
              <CartesianGrid stroke="var(--line)" vertical={false} />
              <Tooltip formatter={display} contentStyle={{ background: 'var(--panel)' }} />
              {['actual', 'test', 'forecast', 'low', 'high'].map((k, i) => (
                <Line
                  key={k}
                  dataKey={k}
                  stroke={['var(--chart-purple)', '#d99023', 'var(--chart-cyan)', '#8294ad', '#8294ad'][i]}
                  strokeWidth={i < 3 ? 2.5 : 1}
                  strokeDasharray={i > 2 ? '4 4' : undefined}
                  dot={false}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
        <p className="muted">
          {data.radius == null
            ? 'Too few validation errors for a stable range.'
            : 'Dashed bounds use the 90th percentile of absolute validation errors. Coverage is uncertain.'}{' '}
          Selection uses lowest validation MAE across two earlier windows. WAPE and MAPE are percentages.
        </p>
      </Panel>
      <Table title="Held-out performance" rows={[{ model: data.model, ...data.test }]} />
      <Table title="Validation results" rows={data.validation} />
      <Table
        title={'Daily estimates · ' + units}
        rows={data.series}
        columns={['date', 'actual', 'test', 'forecast', 'low', 'high']}
      />
    </>
  )
}
function Alerts({ data }) {
  const [severity, set] = useState('All')
  const [metric, pick] = useState('All')
  const rows = data.alerts.filter(
    (x) => (severity === 'All' || x.severity === severity) && (metric === 'All' || x.metric === metric),
  )
  return (
    <>
      <div className="panel control-form">
        <div className="button-row">
          <Picker name="Severity" value={severity} set={set} options={['All', 'High', 'Review']} />
          <Picker
            name="Metric"
            value={metric}
            set={pick}
            options={['All', ...new Set(data.alerts.map((x) => x.metric))]}
          />
        </div>
        <p>
          {data.evaluated_days} covered days. Each flag needs 28 prior daily observations. Ranges use IQR
          fences or rolling deviations. Isolation Forest checks unusual standardized changes after 60
          earlier windows. Flags warrant review and do not prove fraud.
        </p>
      </div>
      <Table title="Events to investigate" rows={rows} />
    </>
  )
}
function Insights({ data }) {
  const [priority, set] = useState('All'),
    [category, pick] = useState('All')
  const rows = data.cards.filter(
    (x) =>
      (priority === 'All' || x.priority === priority) && (category === 'All' || x.category === category),
  )
  return (
    <>
      <Comparison data={data} />
      <div className="button-row">
        <Picker name="Priority" options={['All', 'High', 'Medium', 'Monitor']} value={priority} set={set} />
        <Picker
          name="Category"
          options={['All', 'Sales', 'Delivery', 'Customers']}
          value={category}
          set={pick}
        />
      </div>
      {!rows.length ? (
        <Empty />
      ) : (
        <div className="duo">
          {rows.map((x) => (
            <Panel
              key={x.metric}
              title={x.title}
              subtitle={x.finding}
              action={<span className="priority">{x.priority}</span>}
            >
              <div className="prose">
                <h2>
                  {fmt(x.metric, x.current)} <small className="muted">vs {fmt(x.metric, x.previous)}</small>
                </h2>
                <p>{x.action}</p>
                <b>{x.goal}</b>
              </div>
            </Panel>
          ))}
        </div>
      )}
    </>
  )
}
const inputs = {
  growth: 'Order growth',
  basket: 'AOV change',
  freight: 'Freight per order change',
  cancellation_pct: 'Cancellation rate',
  late_pct: 'Late rate',
  repeat_pct: 'Repeat rate',
}
function Simulator({ data, setScenario, scenario }) {
  const [saved, save] = useState()
  return (
    <>
      <div className="notice">
        Hypothetical estimates · Changes apply once. Delivery and repeat rates affect counts independently
        of merchandise value. No savings are implied.
      </div>
      <Panel
        title="Scenario assumptions"
        subtitle="Percent changes for volume and values. Enter absolute percentages for rates."
      >
        <form
          key={JSON.stringify(scenario)}
          className="control-form"
          onSubmit={(e) => {
            e.preventDefault()
            setScenario(
              Object.fromEntries(
                [...new FormData(e.target)].filter(([, v]) => v !== '').map(([k, v]) => [k, Number(v)]),
              ),
            )
          }}
        >
          <div className="fields">
            {Object.entries(inputs).map(([k, v]) => (
              <label key={k}>
                {v} (%)
                <input
                  name={k}
                  type="number"
                  min={k.endsWith('_pct') ? 0 : -100}
                  max={k.endsWith('_pct') ? 100 : 300}
                  step="any"
                  defaultValue={scenario[k] ?? (k.endsWith('_pct') ? '' : 0)}
                  placeholder={'Baseline ' + display(data.baseline[k])}
                />
              </label>
            ))}
          </div>
          <div className="button-row">
            <button className="btn solid">Calculate</button>
            <button type="button" className="btn" onClick={() => save({ rows: data.results, scenario })}>
              Pin calculated scenario
            </button>
            <button type="reset" className="btn" onClick={() => setScenario({})}>
              Reset inputs
            </button>
          </div>
        </form>
        <p className="muted">
          Delivered volume scales with order growth and the ratio of new to original non-cancellation rates.
          Buyer and timed delivery counts scale proportionally. Fractional counts represent expectations.
        </p>
      </Panel>
      <div className="notice">
        Calculated inputs · {describe(scenario)}
        {saved && ' | Pinned · ' + describe(saved.scenario)}
      </div>
      <Table
        title="Projected metrics · BRL, counts and rates"
        rows={data.results.map((x, i) => (saved ? { ...x, pinned: saved.rows[i].scenario } : x))}
      />
    </>
  )
}
const describe = (x) =>
  Object.entries(x)
    .map(([k, v]) => inputs[k] + ' ' + v + '%')
    .join(', ') || 'Baseline'
export default function Decisions({ params, meta, apply, reset, area, title }) {
  return (
    <>
      <div className="page-heading">
        <div>
          <h1>{title}</h1>
          <p>Historical purchases · Olist Brazil</p>
        </div>
        <Toolbar {...{ meta, params, apply }} />
      </div>
      <Chips {...{ meta, params, apply }} />
      <Analysis key={JSON.stringify(params)} {...{ params, area, apply, reset }} />
    </>
  )
}
function Analysis({ area, params, apply, reset }) {
  const [target, setTarget] = useState('gmv'),
    [horizon, setHorizon] = useState('7'),
    [scenario, setScenario] = useState({})
  const path = area === 'diagnosis' ? 'analytics/root-causes' : area
  const options = area === 'forecasting' ? { ...params, target, horizon } : params
  const query = useQuery({
    queryKey: [path, options, scenario],
    queryFn: async ({ signal }) =>
      (
        await axios({
          url: '/api/v1/' + path,
          params: options,
          signal,
          timeout: 45000,
          ...(area === 'simulator' ? { method: 'post', data: scenario } : {}),
        })
      ).data,
    placeholderData: area === 'simulator' ? (old) => old : undefined,
    retry: false,
  })
  const data = query.data
  return (
    <div className="dashboard">
      {area === 'forecasting' && (
        <div className="button-row">
          <Picker name="Metric" options={['gmv', 'orders']} value={target} set={setTarget} />
          <Picker name="Days" options={['7', '30', '90']} value={horizon} set={setHorizon} />
        </div>
      )}
      {query.isPending ? (
        <Loading />
      ) : query.isError ? (
        <Failure query={query} reset={reset} />
      ) : data.message ? (
        <Empty text={data.message} />
      ) : area === 'diagnosis' ? (
        <Diagnosis {...{ data, apply }} />
      ) : area === 'forecasting' ? (
        <ForecastView data={data} />
      ) : area === 'anomalies' ? (
        <Alerts data={data} />
      ) : area === 'insights' ? (
        <Insights data={data} />
      ) : (
        <fieldset disabled={query.isFetching} className="dashboard">
          <Simulator {...{ scenario, setScenario, data }} />
        </fieldset>
      )}
    </div>
  )
}
