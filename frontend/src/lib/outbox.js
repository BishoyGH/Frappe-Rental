// Offline-tolerant writes (F108) and the queue behind offline handovers (F159).
// `apiWrite` sends a change to the server with an idempotency key. When the network is down the change is kept in
// this browser and sent again, in order, as soon as the connection is back; the key makes a repeat harmless, so a
// request that reached the server but lost its answer is never done twice. Changes the server refuses stay in
// the list with the reason, so nobody loses work silently. `cached` keeps the last good copy of a read for the
// same situation. Everything degrades to plain calls where storage is not available.
import { ref } from 'vue'
import { api } from './api'

const KEY = 'rental-outbox'
const CACHE = 'rental-cache:'

function read() {
  try {
    return JSON.parse(localStorage.getItem(KEY) || '[]')
  } catch {
    return []
  }
}

export const queue = ref(read())
export const online = ref(typeof navigator === 'undefined' ? true : navigator.onLine)
export const syncing = ref(false)

function persist() {
  try {
    localStorage.setItem(KEY, JSON.stringify(queue.value))
  } catch {
    /* private window: the queue lasts until reload */
  }
}

export function isNetworkError(e) {
  if (e?.messages?.length || e?.exc_type || e?.httpStatus) return false
  return !navigator.onLine || e instanceof TypeError || /failed to fetch|network|load failed/i.test(e?.message || '')
}

const newKey = () =>
  globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(36).slice(2)}`

// Returns the server's answer, or { queued: true, id } when the change was kept for later.
export async function apiWrite(method, params = {}, label = '') {
  const key = newKey()
  try {
    return await api(method, { ...params, idempotency_key: key })
  } catch (e) {
    if (!isNetworkError(e)) throw e
    queue.value.push({ id: key, method, params, label: label || method, at: new Date().toISOString() })
    persist()
    online.value = false
    return { queued: true, id: key }
  }
}

export async function flush() {
  if (syncing.value || !queue.value.length) return
  syncing.value = true
  try {
    for (const item of [...queue.value]) {
      if (item.error) continue
      try {
        await api(item.method, { ...item.params, idempotency_key: item.id })
        queue.value = queue.value.filter((q) => q.id !== item.id)
      } catch (e) {
        if (isNetworkError(e)) break
        item.error = e.messages?.[0] || e.message || 'Refused'
      }
      persist()
    }
    online.value = navigator.onLine
  } finally {
    syncing.value = false
    persist()
  }
}

export function discard(id) {
  queue.value = queue.value.filter((q) => q.id !== id)
  persist()
}

// Read through a local copy: fresh data when the server answers, the last saved copy when it does not.
export async function cached(key, fetcher) {
  try {
    const value = await fetcher()
    try {
      localStorage.setItem(CACHE + key, JSON.stringify({ at: Date.now(), value }))
    } catch {
      /* no storage: no offline copy */
    }
    return { value, stale: false }
  } catch (e) {
    if (!isNetworkError(e)) throw e
    try {
      const hit = JSON.parse(localStorage.getItem(CACHE + key) || 'null')
      if (hit) return { value: hit.value, stale: true, at: hit.at }
    } catch {
      /* fall through */
    }
    throw e
  }
}

export function startSync() {
  window.addEventListener('online', () => {
    online.value = true
    flush()
  })
  window.addEventListener('offline', () => (online.value = false))
  if (navigator.onLine) flush()
}
