import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, it, vi } from 'vitest'
import App from './App'
import { getHealth, getFiles } from './services/workspace'

vi.mock('./services/workspace', () => ({ getHealth: vi.fn(), getFiles: vi.fn() }))

const inventory = {
  checked_at: '2026-01-07T12:00:00Z',
  directory: 'data/raw',
  files: [
    { label: 'Orders', filename: 'orders.csv', present: true },
    { label: 'Products', filename: 'products.csv', present: false },
  ],
}

function openWorkspace() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/setup']}><App /></MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  vi.resetAllMocks()
  getHealth.mockResolvedValue({ status: 'ok', environment: 'test' })
  getFiles.mockResolvedValue(inventory)
})

it('waits for the API before deciding whether files are missing', () => {
  getFiles.mockReturnValue(new Promise(() => {}))
  openWorkspace()
  expect(screen.getByText('Checking local files')).toBeInTheDocument()
  expect(screen.queryByText('Missing')).not.toBeInTheDocument()
})

it('renders the API inventory and copies only the relative directory', async () => {
  const user = userEvent.setup()
  openWorkspace()
  expect(await screen.findByText('1 of 2')).toBeVisible()
  expect(screen.getByText('orders.csv')).toBeVisible()
  expect(screen.getByText('Missing')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Copy relative path' }))
  expect(await navigator.clipboard.readText()).toBe('data/raw')
})

it('refreshes an empty checklist and keeps filename presence separate from validation', async () => {
  const user = userEvent.setup()
  getFiles.mockResolvedValueOnce({
    ...inventory, files: inventory.files.map(file => ({ ...file, present: false })),
  }).mockResolvedValue({
    ...inventory, files: inventory.files.map(file => ({ ...file, present: true })),
  })
  openWorkspace()
  expect(await screen.findByText('0 of 2')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Check files' }))
  expect(await screen.findByText('All filenames found')).toBeVisible()
  expect(screen.getByText(/file availability only/)).toBeVisible()
})

it('recovers from a service failure on retry', async () => {
  const user = userEvent.setup()
  getHealth.mockRejectedValueOnce(new Error())
  getFiles.mockRejectedValueOnce(new Error())
  openWorkspace()
  expect(await screen.findByRole('alert')).toHaveTextContent('Workspace API unavailable')
  await user.click(screen.getByRole('button', { name: 'Check files' }))
  expect(await screen.findByText('API connected')).toBeVisible()
  expect(await screen.findByText('1 of 2')).toBeVisible()
})

it('shows a directory error independently of service availability', async () => {
  getFiles.mockRejectedValue(new Error())
  openWorkspace()
  expect(await screen.findByRole('alert')).toHaveTextContent('Cannot read the file list')
  expect(screen.getByText('API connected')).toBeVisible()
})

it('switches theme and hides disabled documentation', async () => {
  getHealth.mockResolvedValue({ status: 'ok', environment: 'production' })
  const user = userEvent.setup()
  openWorkspace()
  await screen.findByText('API connected')
  expect(screen.queryByText('API docs')).not.toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Use dark theme' }))
  expect(document.documentElement).toHaveClass('dark')
  expect(localStorage.getItem('ciq-theme')).toBe('dark')
})
