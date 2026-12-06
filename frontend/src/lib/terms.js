import { ref } from 'vue'
import { api } from './api'

// The words a rental type uses for its items and customers (F261), e.g. Room and Guest.
// `loadTerms(type)` returns { unit, customer }; both fall back to '' so callers use their plain label.
const cache = new Map()

export async function loadTerms(rentalType) {
  if (!rentalType) return {}
  if (!cache.has(rentalType)) {
    try {
      cache.set(rentalType, await api('setup.type_terms', { rental_type: rentalType }))
    } catch {
      cache.set(rentalType, {})
    }
  }
  return cache.get(rentalType)
}

export const useTerms = () => {
  const terms = ref({})
  return {
    terms,
    load: async (rentalType) => {
      terms.value = await loadTerms(rentalType)
    },
  }
}
