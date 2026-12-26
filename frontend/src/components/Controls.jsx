import { useEffect, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { CalendarDays, ChevronDown, Download, LoaderCircle, SlidersHorizontal, X } from 'lucide-react'
import { download, errorMessage, sellers } from '../services/analytics'
import { titleCase, rangeText, states } from '../utils/metrics'

export function Modal({ title, children, close }) {
  const dialog = useRef(null)
  useEffect(() => {
    const el = dialog.current
    el.showModal()
    return () => el.close()
  }, [])
  return (
    <dialog
      ref={dialog}
      aria-label={title}
      onCancel={close}
      onClick={(e) => {
        if (e.target === dialog.current) close()
      }}
    >
      <div className="dialog-inner">
        <div className="row-between">
          <h2>{title}</h2>
          <button className="icon-button" aria-label="Close" onClick={close}>
            <X size={18} />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}

function Dates({ meta, params, apply }) {
  const [draft, setDraft] = useState({ start: params.start, end: params.end })
  function recent(months) {
    const end = new Date(meta.default_end + 'T00:00:00Z')
    const start = new Date(Date.UTC(end.getUTCFullYear(), end.getUTCMonth() - months + 1, 1))
      .toISOString()
      .slice(0, 10)
    setDraft({ start: start < meta.start ? meta.start : start, end: meta.default_end })
  }
  return (
    <form
      className="control-form"
      onSubmit={(e) => {
        e.preventDefault()
        apply(draft)
      }}
    >
      <p>Filter by purchase date. The last complete sales month ends on {meta.default_end}.</p>
      <div className="button-row">
        {[1, 3, 6, 12].map((n) => (
          <button key={n} type="button" className="btn" onClick={() => recent(n)}>
            {n} mo
          </button>
        ))}
        <button
          className="btn"
          type="button"
          onClick={() => setDraft({ start: meta.start, end: meta.end })}
        >
          All history
        </button>
      </div>
      <div className="fields">
        {['start', 'end'].map((k) => (
          <label key={k}>
            {titleCase(k)} date
            <input
              type="date"
              required
              min={meta.start}
              max={meta.end}
              value={draft[k]}
              onChange={(e) => setDraft({ ...draft, [k]: e.target.value })}
            />
          </label>
        ))}
      </div>
      {draft.start > draft.end && <p role="alert">End must be on or after start.</p>}
      <button className="btn solid" disabled={draft.start > draft.end}>
        Apply dates
      </button>
    </form>
  )
}

export const dimensionKeys = ['category', 'state', 'seller', 'status', 'payment', 'product']
export const emptyDimensions = Object.fromEntries(dimensionKeys.map((k) => [k, '']))
const names = {
  category: 'Product category',
  state: 'Customer state',
  seller: 'Seller',
  payment: 'Payment method',
  status: 'Order status',
  product: 'Product',
}
function FilterForm({ meta, params, apply }) {
  const [draft, setDraft] = useState(Object.fromEntries(dimensionKeys.map((k) => [k, params[k] || ''])))
  const [q, setQ] = useState('')
  const options = useQuery({
    queryKey: ['seller-options', q, meta.snapshot],
    queryFn: ({ signal }) => sellers(q, signal),
  })
  const values = {
    category: meta.categories.map((x) => [x.key, titleCase(x.label)]),
    state: meta.states.map((x) => [x, x + ' · ' + states[x]]),
    payment: meta.payments.map((x) => [x, titleCase(x)]),
    status: meta.statuses.map((x) => [x, titleCase(x)]),
    seller: (options.data || []).map((x) => [x.seller_id, x.seller_id.slice(0, 12) + '… · ' + x.origin]),
  }
  if (draft.seller && !values.seller.some(([id]) => id === draft.seller))
    values.seller.unshift([draft.seller, draft.seller])
  return (
    <form
      className="control-form"
      onSubmit={(e) => {
        e.preventDefault()
        apply(draft)
      }}
    >
      <div className="fields">
        {Object.entries(values).map(([key, items]) => (
          <label key={key}>
            {names[key]}
            {key === 'seller' && (
              <input
                aria-label="Find seller"
                placeholder="Search by seller ID"
                value={q}
                onChange={(e) =>
                  setQ(
                    e.target.value
                      .toLowerCase()
                      .replace(/[^a-f0-9]/g, '')
                      .slice(0, 32),
                  )
                }
              />
            )}
            <select
              aria-label={names[key]}
              value={draft[key]}
              onChange={(e) => setDraft({ ...draft, [key]: e.target.value })}
            >
              <option value="">All</option>
              {items.map(([val, text]) => (
                <option key={val} value={val}>
                  {text}
                </option>
              ))}
            </select>
          </label>
        ))}
        <label>
          Product ID
          <input
            placeholder="Optional full ID"
            value={draft.product}
            pattern="[0-9a-f]{32}"
            onChange={(e) => setDraft({ ...draft, product: e.target.value.trim().toLowerCase() })}
          />
        </label>
      </div>
      {options.isError && <p role="alert">Seller lookup unavailable.</p>}
      <p>
        Matching items determine GMV and freight. Payments and ratings cover the entire matched order.
        Payment method selects orders containing that method.
      </p>
      <div className="row-between">
        <button type="button" className="btn" onClick={() => apply(emptyDimensions)}>
          Clear filters
        </button>
        <button className="btn solid">Apply filters</button>
      </div>
    </form>
  )
}

export function ExportButton({ name, params, compact = false }) {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  async function start() {
    setPending(true)
    try {
      await download(name, params)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setPending(false)
    }
  }
  return (
    <>
      <button
        className={compact ? 'btn small' : 'btn solid'}
        disabled={pending}
        onClick={start}
        title={'Export matching ' + name + ' as CSV'}
        aria-label={'Export ' + name + ' CSV'}
      >
        {pending ? <LoaderCircle size={16} className="animate-spin" /> : <Download size={16} />}
        {compact ? 'CSV' : 'Export'}
      </button>
      {error && (
        <Modal title="Export failed" close={() => setError('')}>
          <p role="alert">{error}</p>
        </Modal>
      )}
    </>
  )
}

export function Toolbar({ meta, params, apply, table }) {
  const [modal, setModal] = useState('')
  const active = dimensionKeys.filter((k) => params[k])
  const props = {
    meta,
    params,
    apply: (changes) => {
      apply(changes)
      setModal('')
    },
  }
  return (
    <div className="toolbar">
      <button className="btn date-button" onClick={() => setModal('Purchase dates')}>
        <CalendarDays size={16} />
        {rangeText(params.start, params.end)}
        <ChevronDown size={14} />
      </button>
      <button className="btn" onClick={() => setModal('Filters')}>
        <SlidersHorizontal size={15} />
        Filters{active.length > 0 && ' · ' + active.length}
      </button>
      {table && <ExportButton name={table} params={params} />}
      {modal && (
        <Modal title={modal} close={() => setModal('')}>
          {modal === 'Filters' ? <FilterForm {...props} /> : <Dates {...props} />}
        </Modal>
      )}
    </div>
  )
}

export function Chips({ params, meta, apply }) {
  const active = dimensionKeys.filter((k) => params[k])
  if (!active.length) return null
  return (
    <div className="chips">
      {active.map((k) => {
        const value = params[k]
        const text =
          k === 'category'
            ? meta.categories.find((x) => x.key === value)?.label
            : ['product', 'seller'].includes(k)
              ? value.slice(0, 8) + '…'
              : value
        return (
          <button key={k} onClick={() => apply({ [k]: '' })} title={value}>
            {names[k]} · {titleCase(text || value)} <X size={13} />
          </button>
        )
      })}
      <button onClick={() => apply(emptyDimensions)}>Clear all</button>
    </div>
  )
}
