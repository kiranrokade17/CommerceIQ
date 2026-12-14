import { useQuery } from '@tanstack/react-query'
import { ArrowUpRight, CircleAlert, RefreshCw } from 'lucide-react'
import { getFiles } from '../services/workspace'
import FileChecklist from '../components/FileChecklist'
import SetupGuide from '../components/SetupGuide'

export default function DatasetSetup({ health }) {
  const files = useQuery({ queryKey: ['source-files'], queryFn: getFiles })
  const count = files.data?.files.filter(file => file.present).length
  const busy = files.isFetching || health.isFetching

  function refresh() {
    health.refetch()
    files.refetch()
  }

  return (
    <main className="wrap py-8 sm:py-10">
      <div className="mb-7 flex flex-wrap items-center justify-between gap-5">
        <div>
          <h1>Dataset setup</h1>
          <p className="mt-2 flex flex-wrap items-center gap-x-1 text-sm text-muted">
            Brazilian E-Commerce Public Dataset by
            <a className="inline-flex items-center gap-0.5 font-medium text-brand hover:underline"
              href="https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce" target="_blank" rel="noreferrer">
              Olist <ArrowUpRight size={14} />
            </a>
          </p>
        </div>
        <button type="button" className="primary" onClick={refresh} disabled={busy}>
          <RefreshCw size={16} className={busy ? 'animate-spin' : ''} /> Check files
        </button>
      </div>
      {files.isError ? (
        <section className="card flex items-start gap-3 p-6" role="alert">
          <CircleAlert className="shrink-0 text-amber-600" size={22} />
          <div>
            <h2>{health.isError ? 'Workspace API unavailable' : 'Cannot read the file list'}</h2>
            <p className="body-copy mt-2">
              {health.isError ? 'Start the CommerceIQ API on port 8000, then select Check files.'
                : 'Check that the configured dataset folder exists and is accessible, then select Check files.'}
            </p>
          </div>
        </section>
      ) : files.isPending ? (
        <div className="setup-grid motion-safe:animate-pulse" role="status">
          <span className="sr-only">Checking local files</span>
          <div className="card h-135" /><div className="card h-96" />
        </div>
      ) : (
        <div className="setup-grid">
          <FileChecklist data={files.data} count={count} />
          <SetupGuide directory={files.data.directory} complete={count === files.data.files.length} />
        </div>
      )}
    </main>
  )
}
