import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight, Search, Store } from 'lucide-react'
import { errorMessage, table } from '../services/analytics'
import { fmt, label, number, states, titleCase } from '../utils/metrics'
import { ExportButton, Modal } from './Controls'
import { Empty, More, Panel } from '../charts/Visuals'

const layout = {
  products: [
    'product_id',
    'category',
    'abc',
    'units',
    'gmv',
    'share_pct',
    'freight_pct',
    'rating',
    'cancellation_pct',
  ],
  customers: ['buyer_id', 'segment', 'state', 'recency', 'frequency', 'monetary', 'last_purchase'],
  sellers: [
    'seller_id',
    'origin',
    'score',
    'orders',
    'gmv',
    'share_pct',
    'rating',
    'on_time_pct',
    'cancellation_pct',
    'days',
    'states',
  ],
  categories: [
    'category',
    'orders',
    'gmv',
    'share_pct',
    'cumulative_pct',
    'rating',
    'days',
    'late',
    'delay_days',
  ],
  states: ['state', 'orders', 'customers', 'gmv', 'aov', 'timed', 'late', 'on_time_pct', 'days', 'rating'],
  orders: [
    'order_id',
    'purchase_date',
    'customer_state',
    'status',
    'units',
    'gmv',
    'shipping',
    'paid',
    'rating',
  ],
  reviews: ['order_id', 'purchase_date', 'customer_state', 'signed_delay_days', 'rating', 'review_count'],
}
const drills = {
  product_id: 'product',
  category_key: 'category',
  seller_id: 'seller',
  customer_state: 'state',
  status: 'status',
  state: 'state',
}
function Detail({ row, close, apply }) {
  return (
    <Modal title="Record details" close={close}>
      <div className="record">
        {Object.entries(row).map(([k, v]) => (
          <div className="fact-line" key={k}>
            <span>{label(k)}</span>
            <b>{k.endsWith('_id') ? v : fmt(k, v)}</b>
          </div>
        ))}
      </div>
      <div className="button-row">
        {Object.entries(drills)
          .filter(([k]) => row[k])
          .map(([k, dim]) => (
            <button
              key={k}
              className="btn"
              onClick={() => {
                apply({ [dim]: row[k] })
                close()
              }}
            >
              Filter by {dim}
            </button>
          ))}
      </div>
    </Modal>
  )
}

export function Results({ name, title, params, apply, columns, initial, snapshot, pageSize }) {
  const [page, setPage] = useState(1)
  const [sort, setSort] = useState(initial)
  const [direction, setDirection] = useState('desc')
  const [draft, setDraft] = useState('')
  const [search, setSearch] = useState('')
  const [detail, setDetail] = useState()
  const size = pageSize || 10
  const options = { ...params, page, size, sort, direction, search }
  const result = useQuery({
    queryKey: ['table', snapshot, name, options],
    queryFn: ({ signal }) => table(name, options, signal),
  })
  const { rows = [], total = 0 } = result.data || {}
  const pages = Math.ceil(total / size)
  const fields = columns || layout[name]
  function reorder(key) {
    setSort(key)
    setDirection(sort === key && direction === 'desc' ? 'asc' : 'desc')
    setPage(1)
  }
  return (
    <Panel
      className="results"
      title={title || titleCase(name)}
      action={
        <div className="button-row">
          <form
            className="table-search"
            onSubmit={(e) => {
              e.preventDefault()
              setSearch(draft)
              setPage(1)
            }}
          >
            <input
              aria-label={'Search ' + name}
              type="search"
              maxLength={100}
              placeholder={'Search ' + name}
              value={draft}
              onChange={(e) => {
                setDraft(e.target.value)
                if (!e.target.value) {
                  setSearch('')
                  setPage(1)
                }
              }}
            />
            <button aria-label="Run search">
              <Search size={15} />
            </button>
          </form>
          <ExportButton compact name={name} params={options} />
        </div>
      }
    >
      {result.isPending ? (
        <div className="blank" role="status">
          Loading table…
        </div>
      ) : result.isError ? (
        <div className="blank" role="alert">
          {errorMessage(result.error)}{' '}
          <button className="link-action" onClick={() => result.refetch()}>
            Retry
          </button>
        </div>
      ) : !rows.length ? (
        <Empty text="No matching rows. Try a different search or filter." />
      ) : (
        <>
          <div className="table-scroll">
            <table aria-label={title || name}>
              <thead>
                <tr>
                  {fields.map((key) => {
                    const Icon = sort === key ? (direction === 'asc' ? ArrowUp : ArrowDown) : ArrowUpDown
                    return (
                      <th
                        scope="col"
                        key={key}
                        aria-sort={
                          sort === key ? (direction === 'asc' ? 'ascending' : 'descending') : 'none'
                        }
                      >
                        <button onClick={() => reorder(key)}>
                          {label(key)}
                          <Icon size={12} />
                        </button>
                      </th>
                    )
                  })}
                </tr>
              </thead>
              <tbody>
                {rows.map((row, i) => (
                  <tr key={i} onClick={() => setDetail(row)}>
                    {fields.map((key, j) => {
                      const text = key === 'state' ? states[row.state] || row.state : fmt(key, row[key])
                      return (
                        <td key={key} title={String(row[key] ?? 'Unavailable')}>
                          {j === 0 ? (
                            <button className="row-link" onClick={() => setDetail(row)}>
                              {text}
                            </button>
                          ) : key === 'abc' && row[key] ? (
                            <span className={'band band-' + text}>{text}</span>
                          ) : (
                            text
                          )}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="pager row-between">
            <span>
              {number((page - 1) * size + 1)}–{number((page - 1) * size + rows.length)} of {number(total)}
            </span>
            <div className="button-row">
              <button
                className="icon-button"
                aria-label="Previous page"
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
              >
                <ChevronLeft size={16} />
              </button>
              <span>
                Page {page} of {number(pages)}
              </span>
              <button
                className="icon-button"
                aria-label="Next page"
                disabled={page >= pages}
                onClick={() => setPage(page + 1)}
              >
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
        </>
      )}
      {detail && <Detail row={detail} close={() => setDetail(null)} apply={apply} />}
    </Panel>
  )
}

export function Leaders({ data, go, apply }) {
  return (
    <Panel title="Top sellers" action={<More go={go} to="sellers" />} className="leaders">
      <div className="leader-row leader-head">
        <span>Seller ID</span>
        <span>Orders</span>
        <span>GMV</span>
        <span>Rating</span>
      </div>
      {data.slice(0, 5).map((row) => (
        <button
          title={row.seller_id}
          key={row.seller_id}
          className="leader-row"
          onClick={() => apply({ seller: row.seller_id })}
        >
          <span>
            <i>
              <Store size={15} />
            </i>
            {row.seller_id.slice(0, 8)}
          </span>
          <span>{number(row.delivered)}</span>
          <b>{fmt('gmv', row.gmv, true)}</b>
          <span>
            {row.rating != null ? (
              <>
                <em>★</em> {number(row.rating, 1)}
              </>
            ) : (
              '—'
            )}
          </span>
        </button>
      ))}
      {!data.length && <Empty />}
    </Panel>
  )
}

export function LocalTable({ title, data, fields, filename }) {
  const [page, setPage] = useState(0)
  const [sort, setSort] = useState(fields[0])
  const [asc, setAsc] = useState(true)
  const size = 10
  const list = [...data].sort((a, b) =>
    a[sort] == null
      ? 1
      : b[sort] == null
        ? -1
        : ((a[sort] > b[sort]) - (a[sort] < b[sort])) * (asc ? 1 : -1),
  )
  const csv = [fields, ...list.map((row) => fields.map((key) => row[key]))]
    .map((x) => x.join(','))
    .join('\r\n')
  return (
    <Panel
      className="results"
      title={title}
      action={
        <a
          className="btn small"
          download={filename + '.csv'}
          href={'data:text/csv;charset=utf-8,' + encodeURIComponent(csv)}
        >
          Download CSV
        </a>
      }
    >
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              {fields.map((k) => (
                <th key={k}>
                  <button
                    onClick={() => {
                      setSort(k)
                      setAsc(sort === k ? !asc : false)
                      setPage(0)
                    }}
                  >
                    {label(k)}
                    <ArrowUpDown size={12} />
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {list.slice(page * size, (page + 1) * size).map((row, i) => (
              <tr key={i}>
                {fields.map((k) => (
                  <td key={k}>{k === 'complete' ? (row.complete ? 'Full' : 'Partial') : fmt(k, row[k])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="pager row-between">
        <span>{data.length} periods</span>
        <div className="button-row">
          <button
            className="icon-button"
            aria-label="Previous period page"
            disabled={!page}
            onClick={() => setPage(page - 1)}
          >
            <ChevronLeft size={16} />
          </button>
          {page + 1} / {Math.ceil(data.length / size)}
          <button
            className="icon-button"
            aria-label="Next period page"
            disabled={(page + 1) * size >= data.length}
            onClick={() => setPage(page + 1)}
          >
            <ChevronRight size={16} />
          </button>
        </div>
      </div>
    </Panel>
  )
}
