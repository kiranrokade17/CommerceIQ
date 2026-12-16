import { lazy, Suspense } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Info, SearchX } from 'lucide-react'
import { dashboard, errorMessage } from '../services/analytics'
import { Bars, CategoryRing, Empty, Facts, Metrics, Panel, Status, Trend } from '../charts/Visuals'
import { Leaders, LocalTable, Results } from '../components/Results'
import { Chips, Toolbar, emptyDimensions } from '../components/Controls'
import { humanDate, rangeText, states } from '../utils/metrics'

const Cohort = lazy(() => import('../charts/Cohort'))
const Geography = lazy(() => import('../charts/Geography'))
const configs = {
  overview: ['orders', 'gmv', 'orders', 'customers', 'aov'],
  sales: ['orders', 'gmv', 'payment', 'freight', 'aov'],
  customers: ['customers', 'customers', 'repeat_pct', 'orders', 'aov'],
  products: ['products', 'units', 'gmv', 'aov', 'freight'],
  sellers: ['sellers', 'sellers', 'eligible', 'score', 'strong'],
  delivery: ['orders', 'on_time_pct', 'late', 'days', 'delay_days'],
  geography: ['states', 'gmv', 'customers', 'orders', 'on_time_pct'],
  reviews: ['reviews', 'rating', 'rated', 'low_pct', 'coverage_pct'],
}
export function Loading() {
  return (
    <div className="loading" role="status">
      <span className="sr-only">Loading analytics</span>
      <div className="metric-grid">
        {[1, 2, 3, 4].map((i) => (
          <div className="panel" key={i} />
        ))}
      </div>
      <div className="duo wide">
        <div className="panel" />
        <div className="panel" />
      </div>
    </div>
  )
}
export function Failure({ query, reset }) {
  return (
    <div role="alert" className="panel message">
      <Info size={26} />
      <h2>Analytics unavailable</h2>
      <p>{errorMessage(query.error)}</p>
      <div className="button-row">
        <button className="btn solid" onClick={() => query.refetch()}>
          Try again
        </button>
        {reset && (
          <button className="btn" onClick={reset}>
            Reset filters
          </button>
        )}
      </div>
    </div>
  )
}

export default function Analytics({ area, title, meta, params, apply, go, dark, pageSize, reset }) {
  const result = useQuery({
    queryKey: ['report', area, meta.snapshot, params],
    queryFn: ({ signal }) => dashboard(area, params, signal),
  })
  const [table, ...fields] = configs[area]
  const report = result.data
  const period = report?.window
  const previous = period?.prior_start && report.previous
  return (
    <>
      <div className="page-heading">
        <div>
          <h1>{title}</h1>
          <p>
            {previous
              ? 'Compared with ' + rangeText(period.prior_start, period.prior_end)
              : report
                ? 'Historical purchases · ' + rangeText(period.start, period.end)
                : 'Historical purchases · Brazilian real (BRL)'}
          </p>
        </div>
        <Toolbar {...{ meta, params, apply, table }} />
      </div>
      <Chips {...{ params, meta, apply }} />
      {result.isPending ? (
        <Loading />
      ) : result.isError ? (
        <Failure query={result} reset={reset} />
      ) : !report.summary.orders ? (
        <div className="panel message">
          <SearchX size={32} />
          <h2>No matching orders</h2>
          <p>Choose another period or clear the active filters.</p>
          <button
            className="btn"
            onClick={() => apply({ ...emptyDimensions, start: meta.start, end: meta.end })}
          >
            Show all history
          </button>
        </div>
      ) : (
        <div className="dashboard">
          {!period.complete && (
            <div className="notice">
              <Info size={15} />
              Some months have incomplete delivered sales coverage. Period comparisons are hidden.
            </div>
          )}
          {!report.summary.delivered && (
            <div className="notice">
              <Info size={15} />
              No delivered orders match. Delivery, GMV and review metrics require delivered orders.
            </div>
          )}
          {(params.category || params.seller || params.product || params.payment) && (
            <div className="notice">
              <Info size={15} />
              GMV and freight use matching items. Payments and reviews cover entire matched orders.
            </div>
          )}
          <Metrics fields={fields} report={report} extra={report.sections.seller_quality?.[0]} />
          <Content {...{ area, params, report, apply, go, dark, pageSize }} />
        </div>
      )}
    </>
  )
}

function Content({ area, params, report, apply, go, dark, pageSize }) {
  const { summary: s, sections: d, trend, snapshot } = report
  const common = { params, apply, snapshot, pageSize }
  const grain = params.grain
  const table = (name, title, columns, initial) => (
    <Results
      key={JSON.stringify([params, name, pageSize])}
      {...common}
      {...{ name, title, columns, initial }}
    />
  )
  const chart = (title, fields, compact = false) => (
    <Trend
      key={fields.join()}
      data={trend}
      fields={fields}
      title={title}
      grain={grain}
      compact={compact}
      apply={compact ? null : apply}
    />
  )
  const ring = <CategoryRing categories={d.categories} go={go} apply={apply} />
  const map = (
    <Suspense fallback={<Empty text="Loading state map…" />}>
      <Geography go={go} apply={apply} data={d.states} full={area === 'geography'} />
    </Suspense>
  )
  const leaders = <Leaders go={go} apply={apply} data={d.leaders} />
  const category = (x) => apply({ category: x.category_key })
  const timing = (
    <Bars
      title="Ratings by delivery timing"
      subtitle="Order mean · 1 to 5 stars"
      data={d.timing}
      field="rating"
      name={(x) => x.timing}
    />
  )
  const sales = chart('Sales performance', ['gmv', 'payment'])
  const slow = [...(d.categories || [])].filter((x) => x.timed >= 20).sort((a, b) => b.late - a.late)
  switch (area) {
    case 'overview':
      return (
        <>
          <div className="duo wide">
            {sales}
            {ring}
          </div>
          <div className="duo">
            {map}
            {leaders}
          </div>
          <Facts
            fields={['payment', 'delivered', 'repeat_pct', 'cancellation_pct', 'on_time_pct', 'rating']}
            data={s}
            previous={report.previous}
          />
          <div className="duo">
            {chart('Order volume', ['orders', 'delivered'])}
            <Status data={d.statuses} apply={apply} />
          </div>
          <div className="duo">
            {chart('On-time delivery (%)', ['on_time_pct'], true)}
            {chart('Review score', ['rating'], true)}
          </div>
          {table('orders', 'Order details')}
        </>
      )
    case 'sales':
      return (
        <>
          <div className="duo wide">
            {sales}
            {ring}
          </div>
          <div className="duo">
            {chart('Sales & rolling average', ['gmv', 'rolling'])}
            {chart('Cumulative merchandise value', ['cumulative'], true)}
          </div>
          <LocalTable
            key={JSON.stringify(params)}
            data={trend}
            filename="sales-trends"
            title="Sales trends"
            fields={[
              'period',
              'complete',
              'orders',
              'gmv',
              'payment',
              'aov',
              'growth_pct',
              ...(grain === 'month' ? ['yoy_pct'] : []),
              'rolling',
              'cumulative',
            ]}
          />
          <div className="duo">
            <Bars
              title="Payment methods"
              subtitle="Recorded payments on delivered orders"
              data={d.payments}
              field="amount"
              name="method"
              colors
              onPick={(x) => apply({ payment: x.method })}
            />
            <Bars
              title="Credit card installments"
              subtitle="Transaction count by installment count"
              data={d.installments}
              limit={25}
              field="transactions"
              name={(x) => (x.installments ? x.installments + '×' : 'Unknown')}
            />
          </div>
          <div className="duo">
            <Bars
              title="Purchases by weekday"
              data={d.weekday}
              field="gmv"
              name={(x) =>
                ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][
                  x.weekday - 1
                ]
              }
            />
            {map}
          </div>
          <Bars
            title="Sales by calendar month"
            subtitle="Average GMV across complete months with matching sales. The short history limits seasonal comparisons."
            data={d.season}
            field="gmv"
            limit={12}
            name={(x) =>
              new Date(2000, x.month - 1, 1).toLocaleDateString('en-US', { month: 'short' }) +
              ' · ' +
              x.periods +
              (x.periods === 1 ? ' year' : ' years')
            }
          />
          {table('categories', 'Category Pareto analysis', undefined, 'gmv')}
        </>
      )
    case 'customers':
      return (
        <>
          <div className="duo">
            <Bars
              title="Customer segments"
              subtitle={'RFM reference · ' + humanDate(s.reference_date)}
              data={d.segments}
              name={(x) => x.segment}
              field="customers"
              colors
            />
            <Bars
              title="Segment contribution"
              subtitle="Delivered merchandise by segment"
              data={d.segments}
              name={(x) => x.segment}
              field="gmv"
              colors
            />
          </div>
          <Panel
            title="Cohort retention"
            subtitle="Share of buyers returning after first purchase in this selection. Blank cells lack coverage."
          >
            {d.cohorts.some((x) => x.age > 0) ? (
              <Suspense fallback={<Empty text="Loading retention chart…" />}>
                <Cohort data={d.cohorts} dark={dark} />
              </Suspense>
            ) : (
              <Empty text="Select two or more complete months with returning buyer data." />
            )}
          </Panel>
          <Facts
            data={{ ...d.gaps[0], gap_days: d.gaps[0].days, median_gap_days: d.gaps[0].median_days }}
            fields={['intervals', 'gap_days', 'median_gap_days']}
          />
          <div className="duo">
            {chart('Customers by period', ['customers'])}
            <Bars
              title="Buyers by state"
              name={(x) => states[x.state]}
              field="customers"
              data={[...d.states].sort((a, b) => b.customers - a.customers)}
              onPick={(x) => apply({ state: x.state })}
            />
          </div>
          {table('customers', 'Customer RFM analysis')}
        </>
      )
    case 'products':
      return (
        <>
          <div className="duo wide">
            {chart('Demand trend', ['units'])}
            {ring}
          </div>
          <div className="duo">
            <Bars
              title="ABC contribution"
              subtitle="Delivered GMV by product band"
              name={(x) => x.abc + ' · ' + x.products + ' products'}
              field="gmv"
              data={d.abc}
              colors
            />
            <Bars
              title="Price distribution"
              subtitle="Units by item price in BRL"
              data={d.prices}
              field="units"
              name={(x) => x.band}
            />
          </div>
          <div className="duo">
            <Bars
              title="Volume & delivery"
              subtitle="Average duration for single-item orders with valid dimensions"
              data={d.volume}
              name={(x) => x.band}
              field="days"
            />
            <Bars
              title="Category cancellations"
              subtitle="At least 100 linked orders"
              name="category"
              field="cancellation_pct"
              data={d.categories
                .filter((x) => x.orders >= 100)
                .sort((a, b) => b.cancellation_pct - a.cancellation_pct)}
              onPick={category}
            />
          </div>
          {table('products', 'Product performance')}
          {table('categories', 'Category performance')}
        </>
      )
    case 'sellers':
      return (
        <>
          <div className="duo">
            {leaders}
            {chart('Seller merchandise trend', ['gmv'])}
          </div>
          <div className="duo">
            <Bars
              title="Seller origins"
              subtitle="Delivered GMV by seller state"
              name={(x) => states[x.state]}
              field="gmv"
              data={d.origin}
            />
            <Panel title="Seller scoring" subtitle="Normalized to 100 points">
              <div className="prose">
                <p>
                  Scores weight on-time delivery at {params.service_weight}%, ratings at{' '}
                  {params.rating_weight}% and non-cancellation at {params.completion_weight}%.
                </p>
                <p>
                  Only sellers with 50 linked orders, 30 valid delivery comparisons and 20 rated orders
                  qualify. Mixed baskets share service outcomes.
                </p>
                <button className="btn" onClick={() => go('settings')}>
                  Adjust weights
                </button>
              </div>
            </Panel>
          </div>
          {table('sellers', 'Seller performance')}
        </>
      )
    case 'delivery':
      return (
        <>
          <Facts
            data={s}
            fields={['timed', 'median_days', 'late_pct', 'approval_hours', 'dispatch_hours']}
          />
          <div className="duo">
            {chart('On-time delivery (%)', ['on_time_pct'])}
            <Bars
              title="Actual vs estimated arrival"
              data={d.timing}
              field="orders"
              name={(x) => x.timing}
              colors
            />
          </div>
          <div className="duo">
            {timing}
            <Bars
              title="Freight distribution"
              subtitle="Order count by freight charges in BRL"
              data={d.freight}
              field="orders"
              name={(x) => x.band}
            />
          </div>
          <div className="duo">
            <Bars
              title="Late orders by category"
              subtitle="At least 20 valid timelines"
              name="category"
              field="late"
              data={slow}
              onPick={category}
            />
            <Bars
              title="Late orders by state"
              name={(x) => states[x.state]}
              field="late"
              data={[...d.states].sort((a, b) => b.late - a.late)}
              onPick={(x) => apply({ state: x.state })}
            />
          </div>
          {table(
            'sellers',
            'Delivery by seller',
            ['seller_id', 'origin', 'timed', 'late', 'days', 'delay_days', 'on_time_pct', 'rating'],
            'late',
          )}
          {table('orders', 'Delivery timelines', [
            'order_id',
            'purchase_date',
            'status',
            'customer_state',
            'duration_days',
            'signed_delay_days',
            'shipping',
            'rating',
          ])}
        </>
      )
    case 'geography':
      return (
        <>
          {map}
          <div className="duo">
            <Bars
              title="GMV by customer state"
              data={d.states}
              field="gmv"
              name={(x) => states[x.state]}
              onPick={(x) => apply({ state: x.state })}
            />
            <Bars title="GMV by seller state" data={d.origin} field="gmv" name={(x) => states[x.state]} />
          </div>
          {table('states', 'State comparisons')}
        </>
      )
    case 'reviews':
      return (
        <>
          <div className="duo">
            {chart('Review score trend', ['rating'])}
            <Bars
              title="Review distribution"
              subtitle="All review events on delivered orders"
              name={(x) => '★ ' + x.score}
              field="reviews"
              data={d.scores}
              colors
            />
          </div>
          <div className="duo">
            {timing}
            <Bars
              title="Low ratings by category"
              subtitle="At least 100 rated orders · mean score ≤ 2"
              field="low_pct"
              name="category"
              onPick={category}
              data={d.categories.filter((x) => x.rated >= 100).sort((a, b) => b.low_pct - a.low_pct)}
            />
          </div>
          <div className="notice">
            <Info size={16} />
            Reviews can arrive before the delivery itself. Timing differences describe associations, not
            seller responsibility.
          </div>
          {table(
            'sellers',
            'Seller satisfaction',
            ['seller_id', 'rated', 'rating', 'low_pct', 'on_time_pct', 'days'],
            'rated',
          )}
          {table('reviews', 'Rated orders')}
        </>
      )
  }
}
