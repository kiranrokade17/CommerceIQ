import { useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowUpRight, BookOpen, Moon, Sun } from 'lucide-react'
import { getHealth } from './services/workspace'
import DatasetSetup from './pages/DatasetSetup'

function ThemeSwitch() {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))

  function toggle() {
    const next = !dark
    document.documentElement.classList.toggle('dark', next)
    setDark(next)
    try { localStorage.setItem('ciq-theme', next ? 'dark' : 'light') } catch { /* Private mode */ }
  }

  return (
    <button type="button" className="icon-button" onClick={toggle}
      aria-label={dark ? 'Use light theme' : 'Use dark theme'}>
      {dark ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  )
}

function Header({ health }) {
  const status = health.isPending ? 'Checking API' : health.isError ? 'API offline' : 'API connected'
  return (
    <header className="border-b border-line bg-panel">
      <div className="wrap flex h-17 items-center justify-between">
        <div className="flex items-center gap-2.5">
          <img width="36" height="36" src="/logo.svg" alt="" />
          <span className="text-[21px] tracking-[-0.045em] font-bold">Commerce<span className="text-brand">IQ</span></span>
        </div>
        <div className="flex items-center gap-3 text-[13px] font-medium sm:gap-5">
          <span role="status" className="flex items-center gap-2 text-muted">
            <span className={health.isPending ? 'dot' : health.isError ? 'dot offline' : 'dot connected'} />
            {status}
          </span>
          {health.data && health.data.environment !== 'production' && !health.isError && (
            <a href="/api/docs" target="_blank" rel="noreferrer"
              className="hidden items-center gap-2 border-l border-line pl-5 text-muted hover:text-brand sm:flex">
              <BookOpen size={16} /> API docs <ArrowUpRight size={14} />
            </a>
          )}
          <ThemeSwitch />
        </div>
      </div>
    </header>
  )
}

export default function App() {
  const health = useQuery({ queryKey: ['health'], queryFn: getHealth, refetchInterval: 30_000 })
  return (
    <>
      <Header health={health} />
      <Routes>
        <Route path="/" element={<DatasetSetup health={health} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  )
}
