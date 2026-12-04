import { api } from './api'

// Opens the document's PDF in its rental print layout (F102). Throws the server's message on failure.
export async function printDoc(doctype, name) {
  const out = await api('print_layouts.preview', { doctype, name })
  window.open(out.pdf_url, '_blank', 'noopener')
}
