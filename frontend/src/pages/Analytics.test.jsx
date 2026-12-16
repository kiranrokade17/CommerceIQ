import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import App from '../App'
import { metadata, dashboard, table, sellers } from '../services/analytics'

vi.mock('../services/analytics', () => ({
  metadata: vi.fn(),
  dashboard: vi.fn(),
  table: vi.fn(),
  sellers: vi.fn(),
  download: vi.fn(),
  errorMessage: () => 'API unavailable',
}))
vi.mock('recharts', async (importOriginal) => ({
  ...(await importOriginal()),
  ResponsiveContainer: () => null,
}))

const meta = {
  start: '2016-09-01',
  end: '2018-10-01',
  default_start: '2018-02-01',
  default_end: '2018-07-31',
  snapshot: 'fixture',
  categories: [],
  statuses: ['delivered'],
  payments: [],
  states: ['SP'],
}
const report = {
  window: { start: meta.default_start, end: meta.default_end, complete: true },
  summary: { orders: 12, customers: 10, delivered: 11, gmv: 81.25 },
  previous: null,
  trend: [],
  sections: { categories: [], leaders: [], states: [], statuses: [{ status: 'delivered', orders: 11 }] },
}
function openWorkspace(path = '/') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}
beforeEach(() => {
  vi.clearAllMocks()
  metadata.mockResolvedValue(meta)
  dashboard.mockResolvedValue(report)
  sellers.mockResolvedValue([])
  table.mockResolvedValue({ rows: [{ order_id: 'abc1234567', gmv: 81.25 }], total: 20 })
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
})
afterEach(() => localStorage.clear())

it('shows loading before warehouse metadata is available', () => {
  metadata.mockReturnValueOnce(new Promise(() => {}))
  openWorkspace()
  expect(screen.getByText('Loading analytics')).toBeInTheDocument()
})
it('recovers after a failed analytical request', async () => {
  const user = userEvent.setup()
  dashboard.mockRejectedValueOnce(new Error())
  openWorkspace()
  expect(await screen.findByRole('alert')).toHaveTextContent('API unavailable')
  await user.click(screen.getByText('Try again'))
  expect(await screen.findByTitle('R$81.25', { selector: '.metric-val' })).toBeVisible()
})
it('keeps empty results distinct from failed requests', async () => {
  dashboard.mockResolvedValueOnce({ ...report, summary: { orders: 0 } })
  openWorkspace()
  expect(await screen.findByText('No matching orders')).toBeVisible()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})
it('uses selected server data and requests the next page and sort', async () => {
  const user = userEvent.setup()
  openWorkspace('/?state=SP')
  expect(await screen.findByText('12', { selector: '[data-metric=orders]' })).toBeVisible()
  await user.click(await screen.findByLabelText('Next page'))
  expect(table.mock.calls.at(-1)[1]).toMatchObject({ state: 'SP', page: 2 })
  await user.click(await screen.findByText('GMV', { selector: 'th button' }))
  expect(table.mock.calls.at(-1)[1]).toMatchObject({ page: 1, sort: 'gmv', direction: 'desc' })
})
it('applies global filters and switches to the actual full purchase history', async () => {
  const user = userEvent.setup()
  openWorkspace()
  await user.click(await screen.findByText('Filters'))
  await user.selectOptions(screen.getByLabelText('Customer state'), 'SP')
  await user.click(screen.getByText('Apply filters'))
  expect(dashboard.mock.calls.at(-1)[1]).toMatchObject({ state: 'SP' })
  await user.click(await screen.findByText(/Feb 1/, { selector: '.date-button' }))
  await user.click(screen.getByText('All history'))
  await user.click(screen.getByText('Apply dates'))
  expect(dashboard.mock.calls.at(-1)[1]).toMatchObject({ state: 'SP', start: meta.start, end: meta.end })
})
