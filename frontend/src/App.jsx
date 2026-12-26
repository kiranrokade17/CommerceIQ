import { useEffect, useState } from 'react'
import { lazy, Suspense } from 'react'
import { Activity, ShieldCheck, FileDown, PlayCircle } from 'lucide-react'
import { GitBranch, TrendingUp, ScanSearch, SlidersHorizontal, Lightbulb } from 'lucide-react'
import { Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  ArrowUpRight,
  BookOpen,
  Boxes,
  ChartNoAxesCombined,
  Check,
  ChevronRight,
  Database,
  FileSpreadsheet,
  History,
  LayoutDashboard,
  Map,
  Menu,
  MessageSquareText,
  Moon,
  PanelLeft,
  Search,
  Settings,
  Store,
  Sun,
  Truck,
  Users,
  X,
} from 'lucide-react'
import { getHealth } from './services/workspace'
import { metadata } from './services/analytics'
import { definitions, rangeText } from './utils/metrics'
import { Modal, dimensionKeys } from './components/Controls'
import DatasetSetup from './pages/DatasetSetup'
import Analytics, { Failure, Loading } from './pages/Analytics'
import './dashboard.css'
import './pages/extensions.css'

const Decisions = lazy(() => import('./pages/Decisions'))
const Operations = lazy(() => import('./pages/Operations'))
const operations = {
  replay: ['Replay', 'Historical replay', PlayCircle],
  pipeline: ['Pipeline', 'Pipeline monitoring', Activity],
  quality: ['Data quality', 'Data quality', ShieldCheck],
  reports: ['Reports', 'Reports & exports', FileDown],
}
const decisions = {
  diagnosis: ['Root causes', 'Root cause analysis', GitBranch],
  forecasting: ['Forecasting', 'Historical forecast', TrendingUp],
  anomalies: ['Anomalies', 'Anomaly detection', ScanSearch],
  simulator: ['Simulator', 'Decision simulator', SlidersHorizontal],
  insights: ['Insights', 'Business insights', Lightbulb],
}
const navigation = {
  overview: ['Overview', 'Executive overview', LayoutDashboard],
  sales: ['Sales analytics', 'Sales & revenue analytics', ChartNoAxesCombined],
  customers: ['Customers', 'Customer intelligence', Users],
  products: ['Products', 'Product intelligence', Boxes],
  sellers: ['Sellers', 'Seller performance', Store],
  delivery: ['Delivery', 'Delivery & logistics', Truck],
  geography: ['Geography', 'Geographic analytics', Map],
  reviews: ['Satisfaction', 'Customer satisfaction', MessageSquareText],
  ...decisions,
  ...operations,
  setup: ['Data source', 'Dataset setup', FileSpreadsheet],
  dictionary: ['Data dictionary', 'Data dictionary & methodology', BookOpen],
  settings: ['Settings', 'Workspace settings', Settings],
}
const prefDefaults = { service_weight: 40, rating_weight: 40, completion_weight: 20, pageSize: 10 }

function loadPrefs() {
  try {
    const prefs = JSON.parse(localStorage.getItem('ciq-prefs'))
    if (
      [10, 20, 50].includes(prefs?.pageSize) &&
      [prefs.service_weight, prefs.rating_weight, prefs.completion_weight].every(
        (n) => Number.isInteger(n) && n >= 0 && n <= 100,
      ) &&
      prefs.service_weight + prefs.rating_weight + prefs.completion_weight === 100
    )
      return Object.fromEntries(Object.keys(prefDefaults).map((key) => [key, prefs[key]]))
  } catch {
    /* Storage may be disabled. */
  }
  return prefDefaults
}
function save(key, value) {
  try {
    localStorage.setItem(key, value)
  } catch {
    /* Keep preferences in memory. */
  }
}

function SettingsView({ prefs, setPrefs, dark, toggle, meta, go }) {
  const [draft, setDraft] = useState(prefs)
  const [saved, setSaved] = useState(false)
  const weights = ['service_weight', 'rating_weight', 'completion_weight']
  const valid = weights.reduce((sum, key) => sum + draft[key], 0) === 100
  return (
    <>
      <h1>Workspace settings</h1>
      <div className="duo options">
        <section className="panel control-form">
          <h2>Preferences</h2>
          <button className="btn" onClick={toggle}>
            {dark ? <Sun size={16} /> : <Moon size={16} />}Switch to {dark ? 'light' : 'dark'} theme
          </button>
          <label>
            Rows per table page
            <select
              value={draft.pageSize}
              onChange={(e) => {
                setDraft({ ...draft, pageSize: +e.target.value })
                setSaved(false)
              }}
            >
              {[10, 20, 50].map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </label>
          <h2>Warehouse</h2>
          <p>Brazilian E-Commerce Public Dataset by Olist</p>
          {meta && (
            <>
              <p>{rangeText(meta.start, meta.end)} · BRL</p>
              <p>Refreshed {new Date(meta.refreshed_at).toLocaleString()}</p>
            </>
          )}
          <button className="btn" onClick={() => go('setup')}>
            Inspect source files <ChevronRight size={15} />
          </button>
        </section>
        <form
          className="panel control-form"
          onSubmit={(e) => {
            e.preventDefault()
            if (valid) {
              setPrefs(draft)
              setSaved(true)
            }
          }}
        >
          <h2>Seller score weights</h2>
          <p>Set the percentage contribution of each normalized measure. Changes apply to your browser.</p>
          {weights.map((key, i) => (
            <label key={key}>
              {['On-time delivery', 'Review rating', 'Non-cancellation'][i]} (%)
              <input
                type="number"
                min="0"
                max="100"
                required
                value={draft[key]}
                onChange={(e) => {
                  setSaved(false)
                  setDraft({ ...draft, [key]: +e.target.value })
                }}
              />
            </label>
          ))}
          {!valid && <p role="alert">Weights must add up to 100%.</p>}
          <div className="row-between">
            <button
              className="btn"
              type="button"
              onClick={() => {
                setDraft(prefDefaults)
                setSaved(false)
              }}
            >
              Restore defaults
            </button>
            <button className="btn solid" disabled={!valid}>
              {saved ? (
                <>
                  <Check size={15} />
                  Saved
                </>
              ) : (
                'Save preferences'
              )}
            </button>
          </div>
        </form>
      </div>
    </>
  )
}

function Dictionary({ initial, meta }) {
  const [q, setQ] = useState(initial)
  const matches = Object.entries(definitions).filter(([key, pair]) =>
    (key + ' ' + pair.join(' ')).toLowerCase().includes(q.toLowerCase()),
  )
  return (
    <>
      <h1>Data dictionary & methodology</h1>
      <div className="prose panel dictionary">
        <h2>Historical Olist orders</h2>
        <p>
          {meta && rangeText(meta.start, meta.end) + ' · '}All amounts are BRL. Purchase date determines the
          reporting period. Final order status determines eligibility. GMV, recorded payments and freight
          are distinct amounts. Profit and inventory are unavailable.
        </p>
        <p>
          Customer, product and seller identifiers are anonymized. A matching product or seller narrows item
          amounts. A payment method selects orders containing that tender and retains the full transaction
          mix. Ratings describe whole orders.
        </p>
        <p>
          Previous periods use the same number of calendar months for complete month selections and the same
          number of days otherwise. Comparisons require delivered purchases on every calendar day of the
          source months. Percentages change by percentage points (pp). Partial trend intervals include only
          the selected days.
        </p>
        <p>
          Customer segments use recency, frequency and spend in the selection. Champions bought at least
          three times in the top spending quintile within 90 days. Loyal buyers bought at least twice within
          180 days. Remaining buyers are new within 30 days, potential loyalists within 90 days, at risk
          within 180 days or after repeat purchases, and otherwise hibernating. These rules describe
          history, without predicting churn.
        </p>
        <p>
          Seller scores require at least 50 linked orders, 30 timed orders and 20 rated orders. Delivery
          outcomes have multiple contributors. A low rating can also precede delivery.
        </p>
      </div>
      <div className="dictionary-head">
        <h2>Metric definitions</h2>
        <input
          type="search"
          placeholder="Find a metric"
          aria-label="Find a metric"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>
      <div className="definition-grid">
        {matches.map(([key, [title, description]]) => (
          <article key={key} className="panel">
            <h3>{title}</h3>
            <p>{description}</p>
          </article>
        ))}
      </div>
      {!matches.length && <p>No matching definitions.</p>}
    </>
  )
}

function Finder({ go, close }) {
  const [q, setQ] = useState('')
  const items = [
    ...Object.entries(navigation).map(([id, [name, title, Icon]]) => ({ id, name, title, Icon })),
    ...Object.entries(definitions).map(([key, [title]]) => ({
      id: 'dictionary',
      name: key,
      title,
      Icon: BookOpen,
      term: title,
    })),
  ].filter((item) => (item.name + ' ' + item.title).toLowerCase().includes(q.toLowerCase()))
  const pick = (item) => {
    go(item.id, item.term || '')
    close()
  }
  return (
    <Modal title="Search workspace" close={close}>
      <input
        autoFocus
        type="search"
        aria-label="Search pages and metrics"
        placeholder="Search pages and metrics"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && items.length) pick(items[0])
        }}
      />
      <div className="finder">
        {items.map(({ Icon, title }, i) => (
          <button key={i} onClick={() => pick(items[i])}>
            <Icon size={17} />
            {title}
            <ChevronRight size={14} />
          </button>
        ))}
        {!items.length && <p>No pages or metrics found.</p>}
      </div>
    </Modal>
  )
}

function Shell({ area }) {
  const navigate = useNavigate()
  const [search, setSearch] = useSearchParams()
  const [collapsed, setCollapsed] = useState(false)
  const [mobile, setMobile] = useState(false)
  const [finder, setFinder] = useState(false)
  const [prefs, setPrefState] = useState(loadPrefs)
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const setup = area === 'setup'
  const health = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    refetchInterval: 30000,
    enabled: setup,
  })
  const warehouse = useQuery({
    queryKey: ['warehouse'],
    queryFn: metadata,
    staleTime: 60000,
    enabled: !setup,
  })
  const meta = warehouse.data
  const title = navigation[area][1]
  useEffect(() => {
    const listener = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setFinder(true)
      }
      if (e.key === 'Escape') setMobile(false)
    }
    document.addEventListener('keydown', listener)
    return () => document.removeEventListener('keydown', listener)
  }, [])
  useEffect(() => {
    document.title = title + ' · CommerceIQ'
    window.scrollTo(0, 0)
  }, [title])
  function go(key, term = '') {
    const next = new URLSearchParams(search)
    next.delete('term')
    if (term) next.set('term', term)
    navigate({ pathname: key === 'overview' ? '/' : '/' + key, search: next.toString() })
    setMobile(false)
  }
  function apply(changes) {
    const next = new URLSearchParams(search)
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value)
      else next.delete(key)
    }
    setSearch(next)
    window.scrollTo({ top: 0 })
  }
  const reset = () => setSearch({})
  const { pageSize, ...weights } = prefs
  const params = {
    ...weights,
    start: search.get('start') || meta?.default_start,
    end: search.get('end') || meta?.default_end,
    grain: search.get('grain') || 'week',
  }
  for (const key of dimensionKeys) if (search.get(key)) params[key] = search.get(key)
  function setPrefs(next) {
    setPrefState(next)
    save('ciq-prefs', JSON.stringify(next))
  }
  function toggle() {
    document.documentElement.classList.toggle('dark', !dark)
    setDark(!dark)
    save('ciq-theme', dark ? 'light' : 'dark')
  }
  const nav = (id) => {
    const [name, , Icon] = navigation[id]
    return (
      <button
        key={id}
        className={'nav-item ' + (area === id ? 'selected' : '')}
        aria-current={area === id ? 'page' : undefined}
        title={name}
        aria-label={name}
        onClick={() => go(id)}
      >
        <Icon size={18} strokeWidth={1.8} />
        <span>{name}</span>
      </button>
    )
  }
  const connected = setup ? health.isSuccess : warehouse.isSuccess
  const pending = setup ? health.isPending : warehouse.isPending
  return (
    <div className={'shell ' + (collapsed ? 'collapsed ' : '') + (mobile ? 'menu-open' : '')}>
      {mobile && (
        <button className="backdrop" aria-label="Close navigation" onClick={() => setMobile(false)} />
      )}
      <aside className="sidebar">
        <div className="brand">
          <img src="/logo.svg" width="34" height="34" alt="" />
          <span>
            Commerce<b>IQ</b>
          </span>
          <button className="icon-button mobile" aria-label="Close menu" onClick={() => setMobile(false)}>
            <X size={17} />
          </button>
        </div>
        <nav aria-label="Main navigation">
          <div className="nav-group">
            <small>Analytics</small>
            {Object.keys(navigation).slice(0, 8).map(nav)}
          </div>
          <div className="nav-group">
            <small>Decisions</small>
            {Object.keys(decisions).map(nav)}
          </div>
          <div className="nav-group">
            <small>Workspace</small>
            {Object.keys(operations).map(nav)}
            {['setup', 'dictionary', 'settings'].map(nav)}
          </div>
        </nav>
        <div className="data-badge">
          <div className="database-icon">
            <Database size={18} />
          </div>
          <div>
            <b>Olist Brazil</b>
            <span>
              <i className={'dot ' + (connected ? 'connected' : pending ? '' : 'offline')} />
              {setup
                ? pending
                  ? 'Checking API'
                  : connected
                    ? 'API connected'
                    : 'API offline'
                : pending
                  ? 'Connecting'
                  : connected
                    ? 'Connected'
                    : 'Unavailable'}
            </span>
          </div>
        </div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <button
            className="icon-button desktop"
            aria-label="Toggle sidebar"
            onClick={() => setCollapsed(!collapsed)}
          >
            <PanelLeft size={18} />
          </button>
          <button className="icon-button mobile" aria-label="Open menu" onClick={() => setMobile(true)}>
            <Menu size={20} />
          </button>
          <div className="divider" />
          <button className="search-launch" onClick={() => setFinder(true)} aria-label="Search workspace">
            <Search size={17} />
            <span>Search workspace</span>
            <kbd>Ctrl K</kbd>
          </button>
          <div className="top-end">
            {setup && connected && health.data.environment !== 'production' && (
              <a href="/api/docs" target="_blank" rel="noreferrer">
                API docs <ArrowUpRight size={14} />
              </a>
            )}
            {!setup && meta && (
              <span className="history" title={rangeText(meta.start, meta.end)}>
                <History size={15} />
                Historical data<span>·</span>
                {meta.start.slice(0, 4)}–{meta.end.slice(0, 4)}
              </span>
            )}
            <button
              className="icon-button"
              aria-label={dark ? 'Use light theme' : 'Use dark theme'}
              title="Switch theme"
              onClick={toggle}
            >
              {dark ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            <button
              className="icon-button"
              aria-label="Open methodology"
              title="Data dictionary"
              onClick={() => go('dictionary')}
            >
              <BookOpen size={18} />
            </button>
          </div>
        </header>
        {setup ? (
          <DatasetSetup health={health} />
        ) : (
          <main className="page">
            {area === 'settings' ? (
              <SettingsView {...{ go, prefs, setPrefs, dark, toggle, meta }} />
            ) : area === 'dictionary' ? (
              <Dictionary key={search.get('term')} initial={search.get('term') || ''} meta={meta} />
            ) : warehouse.isPending ? (
              <Loading />
            ) : warehouse.isError ? (
              <Failure query={warehouse} />
            ) : Object.hasOwn(operations, area) ? (
              <Suspense fallback={<Loading />}>
                <Operations key={area} {...{ area, params, meta, apply, title }} />
              </Suspense>
            ) : Object.hasOwn(decisions, area) ? (
              <Suspense fallback={<Loading />}>
                <Decisions key={area} {...{ apply, reset, params, meta, area, title }} />
              </Suspense>
            ) : (
              <Analytics key={area} {...{ go, apply, reset, params, meta, area, title, dark, pageSize }} />
            )}
          </main>
        )}
      </div>
      {finder && <Finder go={go} close={() => setFinder(false)} />}
    </div>
  )
}

export default function App() {
  const area = useLocation().pathname.slice(1) || 'overview'
  return Object.hasOwn(navigation, area) ? <Shell area={area} /> : <Navigate to="/" replace />
}
