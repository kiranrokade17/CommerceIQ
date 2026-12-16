import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1', timeout: 26000 })
const reports = {
  overview: 'overview',
  sales: 'sales/trends',
  customers: 'customers/segments',
  products: 'products/performance',
  sellers: 'sellers/performance',
  delivery: 'delivery/performance',
  geography: 'geography/performance',
  reviews: 'reviews/analysis',
}

async function request(path, params, signal) {
  const { data } = await api.get(path, { params, signal })
  if (!data || typeof data !== 'object') throw new Error('Invalid warehouse response')
  return data
}

export const metadata = ({ signal }) => request('filters', {}, signal)
export const sellers = (q, signal) => request('sellers/options', { q }, signal)
export const dashboard = (area, params, signal) => request(reports[area], params, signal)
export const table = (name, params, signal) => request('tables/' + name, params, signal)

export async function download(name, params) {
  const { data } = await api.get('tables/' + name, {
    params: { ...params, format: 'csv' },
    responseType: 'blob',
  })
  if (!data.type.startsWith('text/csv')) throw new Error('Invalid export')
  const url = URL.createObjectURL(data)
  const link = document.createElement('a')
  link.href = url
  link.download = ['CommerceIQ', name, params.start, params.end].join('_') + '.csv'
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 30000)
}

export function errorMessage(err) {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (err?.response?.status === 422) return 'Check the date range and selected filters.'
  if (err?.response?.status === 413) return 'Reduce the date range before downloading.'
  return 'Check that the API and PostgreSQL are running, then try again.'
}
