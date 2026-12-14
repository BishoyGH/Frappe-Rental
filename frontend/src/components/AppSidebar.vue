<template>
  <aside
    class="hidden w-56 shrink-0 flex-col gap-0.5 border-e bg-surface-menu-bar p-2 sm:flex"
    role="navigation"
    :aria-label="__('Main menu')"
    data-testid="sidebar"
    data-tour="nav"
  >
    <div class="mb-1.5 flex items-center gap-2 rounded p-1.5">
      <img v-if="brand.logo && !lowData" :src="brand.logo" :alt="brand.name" class="h-7 w-7 rounded-md object-contain" data-testid="brand-logo" />
      <div v-else class="brand-mark grid h-7 w-7 place-items-center rounded-md bg-gray-900 text-sm font-semibold text-white">{{ brand.name.slice(0, 1).toUpperCase() }}</div>
      <div class="leading-tight">
        <div class="text-base font-semibold" data-testid="brand-name">{{ brand.name }}</div>
        <div class="text-xs text-ink-gray-5">{{ boot.company }}</div>
      </div>
    </div>
    <div class="flex min-h-0 flex-1 flex-col gap-0.5 overflow-y-auto" data-testid="sidebar-groups">
      <template v-for="section in sections" :key="section.title || section.items[0].route">
        <template v-if="!section.title">
          <router-link
            v-for="item in section.items"
            :key="item.route"
            :to="{ name: item.route }"
            :data-tour="item.route.toLowerCase()"
            class="flex items-center gap-2 rounded px-2 py-1.5 text-base text-ink-gray-7 hover:bg-surface-gray-2"
            :class="isActive(item) && 'bg-surface-white font-medium text-ink-gray-9 shadow-sm'"
          >
            <component :is="icons[item.icon]" class="h-4 w-4 text-ink-gray-6" />
            {{ __(item.label) }}
          </router-link>
        </template>
        <template v-else>
          <button
            type="button"
            class="mx-0 mt-1.5 flex items-center gap-1 rounded px-2 py-1 text-xs font-medium uppercase tracking-wide text-ink-gray-5 hover:bg-surface-gray-2"
            :aria-expanded="isOpen(section)"
            :data-testid="'group-' + section.title"
            @click="toggle(section)"
          >
            <LucideChevronRight class="h-3 w-3 transition-transform rtl:rotate-180" :class="isOpen(section) && 'rotate-90 rtl:rotate-90'" />
            {{ __(section.title) }}
          </button>
          <template v-if="isOpen(section)">
            <router-link
              v-for="item in section.items"
              :key="item.route"
              :to="{ name: item.route }"
              :data-tour="item.route.toLowerCase()"
              class="flex items-center gap-2 rounded px-2 py-1.5 ps-5 text-base text-ink-gray-7 hover:bg-surface-gray-2"
              :class="isActive(item) && 'bg-surface-white font-medium text-ink-gray-9 shadow-sm'"
            >
              <component :is="icons[item.icon]" class="h-4 w-4 text-ink-gray-6" />
              {{ __(item.label) }}
            </router-link>
          </template>
        </template>
      </template>
    </div>
    <div class="flex flex-wrap items-center gap-2 rounded p-1.5 text-sm text-ink-gray-7">
      <Avatar :label="boot.full_name || boot.user" size="sm" />
      <span class="truncate">{{ boot.full_name || boot.user }}</span>
      <button
        type="button"
        class="ms-auto rounded px-1.5 py-0.5 text-xs text-ink-gray-6 hover:bg-surface-gray-2"
        :title="__('Theme')"
        data-testid="theme-toggle"
        @click="cycleMode"
      >
        {{ __(modeLabel[mode]) }}
      </button>
      <button
        type="button"
        class="rounded px-1.5 py-0.5 text-xs hover:bg-surface-gray-2"
        :class="highContrast ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-6'"
        :aria-pressed="highContrast"
        :title="__('High contrast')"
        data-testid="contrast-toggle"
        @click="toggleContrast"
      >
        {{ __('Contrast') }}
      </button>
      <button
        type="button"
        class="rounded px-1.5 py-0.5 text-xs hover:bg-surface-gray-2"
        :class="reduceMotion ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-6'"
        :aria-pressed="reduceMotion"
        :title="__('Reduce motion')"
        data-testid="motion-toggle"
        @click="toggleMotion"
      >
        {{ __('Motion') }}
      </button>
      <button
        type="button"
        class="rounded px-1.5 py-0.5 text-xs hover:bg-surface-gray-2"
        :class="lowData ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-6'"
        :aria-pressed="lowData"
        :title="__('Low-bandwidth mode: no images, no animation')"
        data-testid="lowdata-toggle"
        @click="toggleLowData"
      >
        {{ __('Lite') }}
      </button>
      <button
        type="button"
        class="rounded px-1.5 py-0.5 text-xs hover:bg-surface-gray-2"
        :class="extraCalendar ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-6'"
        :title="__('Extra calendar beside dates: none, Hijri, Coptic or both')"
        data-testid="calendar-toggle"
        @click="cycleCalendar"
      >
        {{ extraCalendar ? calendarNames[extraCalendar] : __('Calendar') }}
      </button>
      <button
        type="button"
        class="rounded px-1.5 py-0.5 text-xs text-ink-gray-6 hover:bg-surface-gray-2"
        :title="__('Digits: 0123 or ٠١٢٣')"
        :aria-label="__('Digits: 0123 or ٠١٢٣')"
        data-testid="numerals-toggle"
        @click="cycleNumerals"
      >
        {{ numerals === 'Arabic-Indic' ? '٠١٢' : '012' }}
      </button>
      <a href="/app" class="text-xs text-ink-gray-5 hover:underline">{{ __('Desk') }}</a>
    </div>
  </aside>
</template>

<script setup>
import { Avatar } from 'frappe-ui'
import { brand } from '../lib/brand'
import LucideBadgeDollarSign from '~icons/lucide/badge-dollar-sign'
import LucideChevronRight from '~icons/lucide/chevron-right'
import LucideBox from '~icons/lucide/box'
import LucideCalendar from '~icons/lucide/calendar'
import LucideClock from '~icons/lucide/clock'
import LucideShield from '~icons/lucide/shield'
import LucideSparkles from '~icons/lucide/sparkles'
import LucideCalendarRange from '~icons/lucide/calendar-range'
import LucideFileText from '~icons/lucide/file-text'
import LucideLayers from '~icons/lucide/layers'
import LucideLayoutDashboard from '~icons/lucide/layout-dashboard'
import LucidePackage from '~icons/lucide/package'
import LucideSearch from '~icons/lucide/search'
import LucideSettings from '~icons/lucide/settings'
import LucideSettings2 from '~icons/lucide/settings-2'
import LucideTag from '~icons/lucide/tag'
import LucideUsers from '~icons/lucide/users'
import { reactive } from 'vue'
import { useRoute } from 'vue-router'
import { boot } from '../boot'
import { __ } from '../lib/translate'
import { cycleCalendar, cycleNumerals, extraCalendar, numerals, highContrast, lowData, reduceMotion, toggleContrast, toggleLowData, toggleMotion } from '../lib/access'
import { cycleMode, mode } from '../lib/theme'
import { sections } from '../nav'

const modeLabel = { auto: 'Auto', light: 'Light', dark: 'Dark' }

const route = useRoute()
const isActive = (item) => route.name === item.route || route.meta.section === item.route

// Open/closed state of the groups, remembered in this browser. The group holding the current page is always open.
const KEY = 'rental_nav_open'
let saved = {}
try {
  saved = JSON.parse(localStorage.getItem(KEY) || '{}')
} catch (e) {
  saved = {}
}
const openState = reactive(saved)
const holdsPage = (section) => section.items.some(isActive)
const isOpen = (section) => holdsPage(section) || (openState[section.title] ?? !!section.open)
function toggle(section) {
  openState[section.title] = !isOpen(section)
  try {
    localStorage.setItem(KEY, JSON.stringify(openState))
  } catch (e) {
    /* storage can be blocked; the menu still works */
  }
}

const icons = {
  'badge-dollar-sign': LucideBadgeDollarSign,
  box: LucideBox,
  calendar: LucideCalendar,
  clock: LucideClock,
  shield: LucideShield,
  sparkles: LucideSparkles,
  'calendar-range': LucideCalendarRange,
  'file-text': LucideFileText,
  layers: LucideLayers,
  'layout-dashboard': LucideLayoutDashboard,
  package: LucidePackage,
  search: LucideSearch,
  settings: LucideSettings,
  'settings-2': LucideSettings2,
  tag: LucideTag,
  users: LucideUsers,
}
const calendarNames = { Hijri: __('Hijri'), Coptic: __('Coptic'), Both: __('Hijri + Coptic') }
</script>
