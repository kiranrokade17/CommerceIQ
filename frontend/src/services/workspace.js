import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1', timeout: 5000 })

export async function getHealth({ signal }) {
  const { data } = await api.get('/health', { signal })
  if (data?.status !== 'ok') throw new Error('Unexpected health response')
  return data
}

export async function getFiles({ signal }) {
  const { data } = await api.get('/setup/files', { signal })
  if (!data?.directory || !Array.isArray(data.files) || !data.files.length ||
      !Number.isFinite(Date.parse(data.checked_at)) ||
      !data.files.every(file => file.label && file.filename && typeof file.present === 'boolean')) {
    throw new Error('Unexpected inventory response')
  }
  return data
}
