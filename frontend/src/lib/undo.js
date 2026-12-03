// Undo toast for destructive actions (F103). The action is held back for a few seconds; Undo cancels it,
// leaving the screen and the server as they were. Leaving the page runs whatever is still waiting, so a
// click is never lost.
import { reactive } from 'vue'

export const pending = reactive([])
const timers = new Map()
let seq = 0

function take(id) {
  const i = pending.findIndex((p) => p.id === id)
  return i === -1 ? null : pending.splice(i, 1)[0]
}

async function commit(id) {
  clearTimeout(timers.get(id))
  timers.delete(id)
  const item = take(id)
  if (item) await item.run()
}

// label: what happened, e.g. "Gift card cancelled". run: the real call. onUndo: put the screen back.
export function undoable(label, run, { onUndo, seconds = 6 } = {}) {
  const id = ++seq
  pending.push({ id, label, run, onUndo, seconds })
  timers.set(id, setTimeout(() => commit(id), seconds * 1000))
  return id
}

export function undo(id) {
  clearTimeout(timers.get(id))
  timers.delete(id)
  const item = take(id)
  if (item?.onUndo) item.onUndo()
}

export const flushPending = () => Promise.all([...timers.keys()].map(commit))
