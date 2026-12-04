// White-label branding (F088): name, logo and accent colour come from the boot data.
import { boot } from '../boot'

export const brand = boot.brand || { name: 'Rental', logo: null, color: null }
const HEX = /^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/

export function applyBrand() {
  const root = document.documentElement
  if (brand.color && HEX.test(brand.color)) {
    root.style.setProperty('--rental-brand', brand.color)
    root.setAttribute('data-brand', '1')
  }
  if (brand.name) document.title = brand.name
}
