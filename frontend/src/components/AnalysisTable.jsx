import { useState } from 'react'
import { ArrowUpDown } from 'lucide-react'
import { Panel, Empty } from '../charts/Visuals'
import { titleCase, number, label } from '../utils/metrics'

export function display(v) {
  if (v == null) return '—'
  if (typeof v === 'number') return number(v, Number.isInteger(v) ? 0 : 2)
  return String(v)
}
function exportRows(fields, rows, title) {
  const escape = (v) =>
    '"' +
    String(typeof v === 'string' && /^[\s]*[=+@-]/.test(v) ? "'" + v : (v ?? '')).replaceAll('"', '""') +
    '"'
  const content = [fields, ...rows.map((x) => fields.map((k) => x[k]))]
    .map((row) => row.map(escape).join(','))
    .join('\r\n')
  const a = document.createElement('a')
  a.download = title + '.csv'
  a.href = URL.createObjectURL(new Blob(['\ufeff', content], { type: 'text/csv' }))
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 30000)
}
export default function AnalysisTable({ title, rows, columns, select }) {
  const [order, setOrder] = useState({})
  const [p, setPage] = useState(0)
  const fields = columns || Object.keys(rows[0] || {})
  const size = 10,
    pages = Math.ceil(rows.length / size),
    page = Math.min(p, Math.max(0, pages - 1))
  const list = order.key
    ? [...rows].sort((a, b) => {
        const x = a[order.key],
          y = b[order.key]
        return ((x > y) - (x < y)) * order.dir
      })
    : rows
  return (
    <Panel
      title={title}
      className="results"
      action={
        list.length > 0 && (
          <button className="btn small" onClick={() => exportRows(fields, list, title)}>
            CSV
          </button>
        )
      }
    >
      {!list.length ? (
        <Empty text="No matching records." />
      ) : (
        <>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  {fields.map((key) => (
                    <th key={key}>
                      <button
                        onClick={() => {
                          setPage(0)
                          setOrder({ key, dir: order.key === key ? -order.dir : -1 })
                        }}
                      >
                        {['mae', 'rmse', 'mape', 'wape', 'gmv'].includes(key)
                          ? key.toUpperCase()
                          : titleCase(key)}
                        <ArrowUpDown size={12} />
                      </button>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {list.slice(page * size, (page + 1) * size).map((x, i) => (
                  <tr key={i}>
                    {fields.map((k, j) => (
                      <td key={k}>
                        {select && j === 0 && x.key ? (
                          <button className="row-link" onClick={() => select(x)}>
                            {titleCase(x[k])}
                          </button>
                        ) : k === 'metric' ? (
                          label(x[k])
                        ) : (
                          display(x[k])
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="pager row-between">
            {number(list.length)} {list.length === 1 ? 'record' : 'records'}
            <div className="button-row">
              <button className="btn small" disabled={!page} onClick={() => setPage(page - 1)}>
                Previous
              </button>
              {page + 1} / {pages}
              <button className="btn small" disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>
                Next
              </button>
            </div>
          </div>
        </>
      )}
    </Panel>
  )
}
