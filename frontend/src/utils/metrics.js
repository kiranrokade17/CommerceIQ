export const definitions = {
  gmv: [
    'Gross merchandise value',
    'Sum of delivered item prices in BRL. Excludes freight. Category, product and seller selections include only matching items.',
  ],
  orders: [
    'Total orders',
    'Count of distinct orders at purchase date, including cancellations and other non-delivered statuses.',
  ],
  customers: [
    'Unique customers',
    'Distinct customer_unique_id values with a delivered purchase during the selection.',
  ],
  aov: [
    'Average order value',
    'Delivered merchandise divided by delivered orders with priced items. A line filter uses matching amounts only.',
  ],
  payment: [
    'Payment value',
    'Sum of recorded payments on delivered orders. Split payments are combined once per order. Missing amounts stay unknown.',
  ],
  freight: [
    'Freight charges',
    'Freight on delivered items. Charges do not establish actual shipping expenses.',
  ],
  delivered: [
    'Delivered orders',
    'Count of orders whose final status is delivered, even if delivery dates are missing.',
  ],
  repeat_pct: [
    'Repeat purchase rate',
    'Percentage of delivered buyers with at least two delivered orders in this selection.',
  ],
  cancellation_pct: [
    'Cancellation rate',
    'Percentage of selected orders with status canceled. Item-based breakdowns require linked items.',
  ],
  on_time_pct: [
    'On-time delivery',
    'Percentage of eligible delivered orders arriving on or before the promised calendar date.',
  ],
  rating: [
    'Average review score',
    'Average of order-level mean review scores for rated delivered orders. Each order receives one vote.',
  ],
  late_pct: ['Late delivery rate', 'Percentage of eligible deliveries after the estimated calendar day.'],
  timed: ['Timed deliveries', 'Delivered orders with a valid purchase, delivery and estimated date.'],
  days: [
    'Average delivery time',
    'Mean elapsed days between purchase and delivery. Negative or missing intervals are excluded.',
  ],
  median_days: ['Median delivery time', '50th percentile of valid elapsed delivery durations.'],
  delay_days: ['Average delay', 'Mean calendar days overdue, restricted to late deliveries.'],
  approval_hours: [
    'Time to approval',
    'Mean hours from purchase to approval on delivered orders with ordered timestamps.',
  ],
  dispatch_hours: [
    'Time to dispatch',
    'Mean hours from valid approval to carrier handoff for delivered orders.',
  ],
  late: ['Late deliveries', 'Eligible deliveries after the estimated calendar date.'],
  units: ['Items sold', 'Delivered order lines. Each line counts as one item.'],
  rated: ['Rated orders', 'Delivered orders with at least one submitted rating.'],
  low_pct: ['Low ratings', 'Share of rated delivered orders averaging two stars or fewer.'],
  coverage_pct: ['Review coverage', 'Percentage of delivered orders with a rating.'],
  score: [
    'Seller score',
    'Weighted mean of on-time percentage, rating rescaled from 1–5 to 0–100, and 100 minus cancellation percentage. Requires 50 linked orders, 30 valid promises and 20 ratings.',
  ],
  abc: [
    'ABC band',
    'Products sorted by delivered GMV. Prior cumulative share below 80% is A, below 95% is B, otherwise C.',
  ],
  recency: [
    'Recency',
    'Days since the last delivered purchase, as of one day after the last delivered purchase in the selection.',
  ],
  frequency: ['Frequency', 'Number of delivered orders per buyer in the selected period.'],
  monetary: ['Monetary value', 'Sum of selected delivered merchandise per buyer, in BRL.'],
  rolling: [
    'Rolling GMV',
    'Mean delivered GMV across 7 daily, 4 weekly or 3 monthly complete observations.',
  ],
  growth_pct: [
    'Period growth',
    'Percent change in GMV over the previous full period. Missing, partial or zero baselines have no comparison.',
  ],
  yoy_pct: [
    'Annual growth',
    'Percent change versus the same month a year earlier when both complete months are selected.',
  ],
}
export const labels = {
  gap_days: 'Average purchase gap',
  median_gap_days: 'Median purchase gap',
  gmv: 'GMV',
  aov: 'Avg. order value',
  customers: 'Unique customers',
  on_time_pct: 'On-time rate',
  rating: 'Avg. review',
  days: 'Delivery time',
  median_days: 'Median delivery',
  delay_days: 'Avg. delay',
  paid: 'Payment',
  shipping: 'Freight',
  amount: 'Payment value',
  score: 'Seller score',
  frequency: 'Orders',
  monetary: 'Spend',
  recency: 'Recency',
  origin: 'Origin',
  low_pct: 'Low ratings',
  state: 'Customer state',
  status: 'Order status',
  category: 'Category',
  payment_method: 'Payment method',
  seller: 'Seller',
  periods: 'Periods',
  cumulative: 'Cumulative GMV',
  cumulative_pct: 'Cumulative share',
  share_pct: 'GMV share',
  freight_pct: 'Freight / price',
  growth_pct: 'Growth',
  yoy_pct: 'YoY',
  period: 'Purchase period',
  eligible: 'Scored sellers',
  sellers: 'Active sellers',
  strong: 'Score ≥ 90',
  intervals: 'Purchase gaps',
  order_id: 'Order ID',
  seller_id: 'Seller ID',
  product_id: 'Product ID',
  buyer_id: 'Customer ID',
  abc: 'ABC',
  signed_delay_days: 'Delay',
  duration_days: 'Duration',
  states: 'States served',
  customer_state: 'State',
}
export const titleCase = (value) =>
  String(value ?? '')
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
export const label = (key) => labels[key] || definitions[key]?.[0] || titleCase(key)
export const money = [
  'gmv',
  'aov',
  'freight',
  'payment',
  'amount',
  'monetary',
  'shipping',
  'paid',
  'cumulative',
  'rolling',
]
export const number = (v, digits = 0) =>
  Number(v).toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
export function short(v) {
  if (v == null) return '—'
  if (Math.abs(v) >= 1e6) return number(v / 1e6, 2) + 'M'
  if (Math.abs(v) >= 1000) return number(v / 1000, 1).replace(/\.0$/, '') + 'K'
  return number(v, Number.isInteger(v) ? 0 : 1)
}
export function fmt(key, v, compact = false) {
  if (v == null) return '—'
  if (key.endsWith('_id')) return v.slice(0, 8) + '…'
  if (typeof v === 'boolean') return v ? 'Yes' : 'No'
  if (typeof v === 'string')
    return ['category', 'status', 'method', 'segment'].includes(key) ? titleCase(v) : v
  if (money.includes(key)) return 'R$' + (compact && Math.abs(v) >= 10000 ? short(v) : number(v, 2))
  if (key.endsWith('_pct')) return number(v, 2) + '%'
  if (key === 'rating') return number(v, 2)
  if (key === 'score' || key === 'frequency') return number(v, 1)
  if (key.endsWith('days') || key === 'recency') return number(v, 1) + ' d'
  if (key.endsWith('_hours')) return number(v, 1) + ' h'
  return number(v)
}
export const humanDate = (iso, year = true) =>
  iso
    ? new Date(iso + 'T00:00:00Z').toLocaleDateString('en-US', {
        day: 'numeric',
        month: 'short',
        year: year ? 'numeric' : undefined,
        timeZone: 'UTC',
      })
    : '—'
export const rangeText = (from, to) =>
  humanDate(from, from?.slice(0, 4) !== to?.slice(0, 4)) + ' – ' + humanDate(to)
export function periodText(iso, grain) {
  return new Date(iso + 'T00:00:00Z').toLocaleDateString('en-US', {
    month: 'short',
    ...(grain === 'month' ? { year: '2-digit' } : { day: 'numeric' }),
    timeZone: 'UTC',
  })
}
export const palette = ['#5749ed', '#0faac1', '#9281f9', '#f5a647', '#ef7990', '#c4ccde']
export const states = {
  AC: 'Acre',
  AL: 'Alagoas',
  AP: 'Amapá',
  AM: 'Amazonas',
  BA: 'Bahia',
  CE: 'Ceará',
  DF: 'Distrito Federal',
  ES: 'Espírito Santo',
  GO: 'Goiás',
  MA: 'Maranhão',
  MT: 'Mato Grosso',
  MS: 'Mato Grosso do Sul',
  MG: 'Minas Gerais',
  PA: 'Pará',
  PB: 'Paraíba',
  PR: 'Paraná',
  PE: 'Pernambuco',
  PI: 'Piauí',
  RJ: 'Rio de Janeiro',
  RN: 'Rio Grande do Norte',
  RS: 'Rio Grande do Sul',
  RO: 'Rondônia',
  RR: 'Roraima',
  SC: 'Santa Catarina',
  SP: 'São Paulo',
  SE: 'Sergipe',
  TO: 'Tocantins',
}
