import { useEffect, useState } from 'react'
import folderIcon from '../assets/folder.svg'
import { Check, Copy, Folder, ShieldCheck } from 'lucide-react'

function Directory({ path }) {
  const [status, setStatus] = useState('')
  useEffect(() => {
    if (!status) return
    const timer = setTimeout(() => setStatus(''), 2500)
    return () => clearTimeout(timer)
  }, [status])

  async function copy() {
    try {
      await navigator.clipboard.writeText(path)
      setStatus('Copied')
    } catch {
      setStatus('Select and copy the path manually.')
    }
  }
  return (
    <>
      <div className="mt-3 flex items-center gap-2 rounded-lg border border-line bg-canvas py-1.5 pr-1.5 pl-3">
        <Folder className="shrink-0 text-brand" size={17} />
        <code className="grow text-[13px] break-all text-ink select-all">{path}</code>
        <button className="icon-button shrink-0" type="button" aria-label="Copy relative path" onClick={copy}>
          {status === 'Copied' ? <Check size={16} /> : <Copy size={16} />}
        </button>
      </div>
      <span role="status" className="block text-xs text-brand">{status}</span>
    </>
  )
}

export default function SetupGuide({ directory, complete }) {
  return (
    <aside className="card" aria-labelledby="guide-heading">
      <div className="illustration">
        <img src={folderIcon} width="320" height="148" alt="" />
      </div>
      <div className="space-y-5 p-6">
        <h2 id="guide-heading">{complete ? 'All filenames found' : 'Add your dataset'}</h2>
        {complete ? (
          <>
            <p className="body-copy">
              All required filenames are present. This checklist shows file availability only.
            </p>
            <div>
              <h3>Source folder</h3>
              <Directory path={directory} />
            </div>
            <div>
              <h3>Data validation</h3>
              <p className="body-copy">
                The local pipeline checks columns, data types and relationships before loading.
                Find its latest results in <code className="break-all">reports/dataset_validation_report.json</code>.
              </p>
            </div>
          </>
        ) : (
          <ol className="steps">
            <li><div><h3>Extract the ZIP archive</h3>
              <p>Unzip your downloaded Olist dataset.</p></div></li>
            <li><div className="min-w-0 grow"><h3>Copy the nine CSV files</h3>
              <p>Place them directly in this folder inside your CommerceIQ project.</p>
              <Directory path={directory} /></div></li>
            <li><div><h3>Refresh the checklist</h3>
              <p>Select <strong>Check files</strong> to see which filenames are present.</p></div></li>
          </ol>
        )}
        <div className="flex items-start gap-2.5 border-t border-line pt-5 text-[13px] leading-5 text-muted">
          <ShieldCheck size={18} className="mt-0.5 shrink-0 text-brand" />
          <span>Files stay on your device. This check only reads filenames.</span>
        </div>
      </div>
    </aside>
  )
}
