import { useState } from 'react'
import axios from 'axios'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Panel } from '../charts/Visuals'
import { Toolbar, Chips } from '../components/Controls'
import Table, { display } from '../components/AnalysisTable'
import { Loading, Failure } from './Analytics'
import { Picker } from './Decisions'
import { titleCase, number } from '../utils/metrics'
import { errorMessage } from '../services/analytics'

const paths = { pipeline: 'pipeline/status', quality: 'data-quality', replay: 'replay' }
function Totals({ values }) {
  return (
    <div className="panel facts">
      {Object.entries(values).map(([k, v]) => (
        <div key={k}>
          <span>{titleCase(k)}</span>
          <strong style={{ overflowWrap: 'anywhere' }}>{display(v)}</strong>
        </div>
      ))}
    </div>
  )
}
function Replay({ data, refresh }) {
  const [size, setSize] = useState('500')
  const send = useMutation({
    mutationFn: (action) =>
      axios.post(
        '/api/v1/replay/' + action,
        { batch_size: Number(size) },
        { headers: { 'X-CommerceIQ': 'workspace' } },
      ),
    onSuccess: refresh,
  })
  const running = data.state === 'running'
  return (
    <>
      <div className="notice">Historical Replay Mode — Not a Live Commercial Data Feed.</div>
      <Panel
        title={'Session ' + (data.id ?? '') + ' · ' + titleCase(data.state)}
        subtitle={
          data.cutoff
            ? 'Records available through ' + data.cutoff.replace('T', ' ')
            : 'No purchases released yet'
        }
      >
        <div className="control-form">
          <div className="button-row">
            <Picker name="Batch size" value={size} set={setSize} options={['100', '500', '1000', '5000']} />
            <button
              className="btn solid"
              disabled={!data.interval || send.isPending || data.stale || data.state === 'complete'}
              onClick={() =>
                send.mutate(
                  running
                    ? 'pause'
                    : data.state === 'paused' && data.batch_size === Number(size)
                      ? 'resume'
                      : 'start',
                )
              }
            >
              {running ? 'Pause' : data.state === 'paused' ? 'Resume' : 'Start replay'}
            </button>
            <button
              className="btn"
              disabled={!data.interval || send.isPending || data.state === 'idle'}
              onClick={() => send.mutate('reset')}
            >
              Archive and reset
            </button>
          </div>
          <p>
            {data.interval
              ? 'Releases ' +
                (running ? data.batch_size : size) +
                ' orders every ' +
                data.interval +
                ' seconds.'
              : 'Scheduler disabled. Set CIQ_REPLAY_SECONDS on the API process and restart.'}{' '}
            Reset archives this session and opens an empty paused session. Only this page uses replay data.
          </p>
          {data.stale && <p role="alert">Warehouse changed. Archive and reset to use the new snapshot.</p>}
          {send.isError && <p role="alert">{errorMessage(send.error)}</p>}
        </div>
      </Panel>
      {data.id && <Totals values={data.totals} />}
      <Table
        title="Recent replay events"
        rows={data.events}
        columns={['action', 'released', 'cutoff', 'alert', 'recorded']}
      />
    </>
  )
}
const descriptions = {
  executive: 'Performance, delivery and review measures against the preceding eligible period.',
  quality:
    'Source acceptance and reconciliation across the entire warehouse. Purchase filters do not apply.',
  customers: 'Historical buyer counts, frequency, recency and merchandise by segment.',
  sellers: 'Top 20 sellers by delivered merchandise value with service and rating evidence.',
  forecast: 'Chronological validation scores and final test error on completed history.',
}
function Downloads({ meta, params, apply }) {
  const [kind, setKind] = useState('executive'),
    [format, setFormat] = useState('pdf'),
    [target, setTarget] = useState('gmv'),
    [horizon, setHorizon] = useState('7')
  const download = useMutation({
    mutationFn: async () => {
      const options = kind === 'quality' ? { kind, format } : { ...params, kind, format, target, horizon }
      try {
        const r = await axios.get('/api/v1/reports/export', {
          params: options,
          responseType: 'blob',
          timeout: 45000,
        })
        const link = document.createElement('a')
        link.href = URL.createObjectURL(r.data)
        link.download = 'CommerceIQ-' + kind + '.' + format
        link.click()
        setTimeout(() => URL.revokeObjectURL(link.href), 30000)
      } catch (e) {
        if (e.response?.data?.type === 'application/json') {
          const detail = JSON.parse(await e.response.data.text()).detail
          if (typeof detail === 'string') throw Error(detail, { cause: e })
        }
        throw Error(errorMessage(e), { cause: e })
      }
    },
  })
  return (
    <>
      {kind !== 'quality' && (
        <>
          <Toolbar {...{ meta, params, apply }} />
          <Chips {...{ meta, params, apply }} />
        </>
      )}
      <div className="duo wide">
        <Panel
          title="Choose a report"
          subtitle="Each file includes the source snapshot and generation time."
        >
          <div className="prose">
            {Object.entries(descriptions).map(([k, v]) => (
              <button
                key={k}
                className="report-choice"
                aria-pressed={kind === k}
                onClick={() => {
                  setKind(k)
                  download.reset()
                }}
              >
                <b>{titleCase(k)}</b>
                <p>{v}</p>
              </button>
            ))}
          </div>
        </Panel>
        <Panel title={titleCase(kind) + ' report'}>
          <div className="prose">
            <Picker name="Format" options={['pdf', 'xlsx', 'csv']} value={format} set={setFormat} />
            {kind === 'forecast' && (
              <>
                <Picker name="Target" options={['gmv', 'orders']} value={target} set={setTarget} />
                <Picker name="Days" options={['7', '30', '90']} value={horizon} set={setHorizon} />
              </>
            )}
            <button className="btn solid" disabled={download.isPending} onClick={() => download.mutate()}>
              {download.isPending ? 'Preparing…' : 'Download ' + format.toUpperCase()}
            </button>
            {download.isError && <p role="alert">{download.error.message}</p>}
            <p>For individual records, open the matching dashboard and choose CSV above the table.</p>
          </div>
        </Panel>
      </div>
    </>
  )
}
export default function Operations({ area, title, meta, params, apply }) {
  const query = useQuery({
    queryKey: ['operations', area, meta.snapshot],
    enabled: area !== 'reports',
    queryFn: async ({ signal }) =>
      (await axios.get('/api/v1/' + paths[area], { signal, timeout: 30000 })).data,
    refetchInterval: area === 'replay' ? 4000 : 30000,
  })
  const data = query.data
  return (
    <>
      <div className="page-heading">
        <div>
          <h1>{title}</h1>
          <p>
            {area === 'reports'
              ? 'Historical business summaries'
              : 'Local PostgreSQL · independent of purchase filters'}
          </p>
        </div>
        {area !== 'reports' && (
          <button className="btn" onClick={() => query.refetch()}>
            Refresh
          </button>
        )}
      </div>
      <div className="dashboard">
        {area === 'reports' ? (
          <Downloads {...{ meta, params, apply }} />
        ) : query.isPending ? (
          <Loading />
        ) : query.isError ? (
          <Failure query={query} />
        ) : area === 'replay' ? (
          <Replay data={data} refresh={() => query.refetch()} />
        ) : area === 'pipeline' ? (
          <>
            <Totals
              values={{
                latest: data[0]?.status,
                runs: data.length,
                failed: data.filter((x) => x.status === 'failed').length,
                unchanged: data.filter((x) => x.status === 'unchanged').length,
              }}
            />
            <Table
              title="Recent ingestion runs"
              rows={data}
              columns={[
                'status',
                'mode',
                'seconds',
                'sources',
                'input_rows',
                'rejected',
                'started_at',
                'finished_at',
                'run_id',
              ]}
            />
            <div className="notice">
              Only successful changed loads publish a snapshot. Unchanged runs skip loading. Failed
              transactions leave the prior warehouse intact.
            </div>
          </>
        ) : (
          <>
            <Totals values={data.checks} />
            <Table title="Latest load by source" rows={data.files} />
            <div className="notice">
              {number(data.files.reduce((s, x) => s + x.rejected, 0))} excluded records. Repeated
              geolocation records are removed and accepted coordinates are grouped by postal prefix. Missing
              ratings and delivery dates reduce eligible samples.
            </div>
          </>
        )}
      </div>
    </>
  )
}
