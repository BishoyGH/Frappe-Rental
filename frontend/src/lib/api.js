import { call } from 'frappe-ui'

// The SPA only talks to frappe_rental.api.*
export const api = (method, params = {}) => call(`frappe_rental.api.${method}`, params)

// Methods on a document (Rental Order, Rental Handover) are called the native way.
// run_doc_method answers {docs, message}; frappe-ui's call() hands back that whole object, so unwrap it.
export const docCall = async (doctype, name, method, args = {}) => {
  const res = await call('run_doc_method', { dt: doctype, dn: name, method, args: JSON.stringify(args) })
  return res && typeof res === 'object' && 'docs' in res ? res.message : res
}

// Whitelisted module functions of a DocType controller.
export const doctypeCall = (doctype, method, params = {}) => {
  const mod = doctype.toLowerCase().replace(/ /g, '_')
  return call(`frappe_rental.rental.doctype.${mod}.${mod}.${method}`, params)
}
