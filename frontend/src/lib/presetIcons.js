// Bundled Lucide icons for preset categories and archetypes (F264); names come from `rental/presets/icons.py`.
// Imported one by one so only these end up in the bundle; no external icon service.
import { markRaw } from 'vue'
import Armchair from '~icons/lucide/armchair'
import BedDouble from '~icons/lucide/bed-double'
import Briefcase from '~icons/lucide/briefcase'
import Building2 from '~icons/lucide/building-2'
import CalendarRange from '~icons/lucide/calendar-range'
import Camera from '~icons/lucide/camera'
import Car from '~icons/lucide/car'
import Clock from '~icons/lucide/clock'
import DoorOpen from '~icons/lucide/door-open'
import HandHelping from '~icons/lucide/hand-helping'
import HardHat from '~icons/lucide/hard-hat'
import House from '~icons/lucide/house'
import KeyRound from '~icons/lucide/key-round'
import Landmark from '~icons/lucide/landmark'
import Layers from '~icons/lucide/layers'
import Package from '~icons/lucide/package'
import PartyPopper from '~icons/lucide/party-popper'
import Repeat from '~icons/lucide/repeat'
import Ship from '~icons/lucide/ship'
import Shirt from '~icons/lucide/shirt'
import Stethoscope from '~icons/lucide/stethoscope'
import Tractor from '~icons/lucide/tractor'
import Trophy from '~icons/lucide/trophy'
import Truck from '~icons/lucide/truck'
import UserRoundCog from '~icons/lucide/user-round-cog'
import Warehouse from '~icons/lucide/warehouse'
import Wrench from '~icons/lucide/wrench'

const ICONS = {
  armchair: Armchair, 'bed-double': BedDouble, briefcase: Briefcase, 'building-2': Building2, 'calendar-range': CalendarRange,
  camera: Camera, car: Car, clock: Clock, 'door-open': DoorOpen, 'hand-helping': HandHelping, 'hard-hat': HardHat,
  house: House, 'key-round': KeyRound, landmark: Landmark, layers: Layers, package: Package, 'party-popper': PartyPopper,
  repeat: Repeat, ship: Ship, shirt: Shirt, stethoscope: Stethoscope, tractor: Tractor, trophy: Trophy, truck: Truck,
  'user-round-cog': UserRoundCog, warehouse: Warehouse, wrench: Wrench,
}
Object.values(ICONS).forEach(markRaw)

export const presetIcon = (name) => ICONS[name] || Package
