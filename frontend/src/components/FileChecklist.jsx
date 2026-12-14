import {
  Box, CreditCard, Languages, ListOrdered, MapPin, ShoppingBag, Star,
  Store, Users, FileSpreadsheet, CircleCheck, Clock3,
} from 'lucide-react'

const icons = {
  Customers: Users,
  Orders: ShoppingBag,
  'Order items': ListOrdered,
  Payments: CreditCard,
  Reviews: Star,
  Products: Box,
  Sellers: Store,
  Geolocation: MapPin,
  'Category translations': Languages,
}

function SourceRow({ file }) {
  const Icon = icons[file.label] ?? FileSpreadsheet
  return (
    <tr>
      <th scope="row">
        <div className="flex items-center gap-3">
          <span className="source-icon"><Icon size={16} /></span>
          <span>{file.label}</span>
        </div>
      </th>
      <td className="filename">{file.filename}</td>
      <td className="state">
        <span className={file.present ? 'tag present' : 'tag missing'}>
          {file.present ? <CircleCheck size={13} /> : <span className="size-1.5 rounded-full bg-amber-500" />}
          {file.present ? 'Found' : 'Missing'}
        </span>
      </td>
    </tr>
  )
}

export default function FileChecklist({ data, count }) {
  const time = new Date(data.checked_at)
  return (
    <section className="card" aria-labelledby="files-heading">
      <div className="flex items-center justify-between gap-2 px-5 py-5 sm:px-6">
        <h2 id="files-heading">Required files</h2>
        <div className="flex items-center gap-3">
          <progress aria-label="Files found" max={data.files.length} value={count} />
          <span role="status" className="text-[13px] font-medium text-muted">
            <strong className="text-ink">{count} of {data.files.length}</strong> found
          </span>
        </div>
      </div>
      <table aria-labelledby="files-heading">
        <thead><tr><th scope="col">Source</th><th scope="col">Filename</th><th scope="col">Status</th></tr></thead>
        <tbody>{data.files.map(file => <SourceRow file={file} key={file.filename} />)}</tbody>
      </table>
      <div className="flex items-center gap-2 border-t border-line px-5 py-3.5 text-xs text-muted sm:px-6">
        <Clock3 size={14} /> Last checked
        <time dateTime={data.checked_at}>{time.toLocaleTimeString()}</time>
      </div>
    </section>
  )
}
