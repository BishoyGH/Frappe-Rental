<template>
  <PageHeader :title="__('Dashboard')" icon="📊" :hint="__('Your day at a glance. Use Customise to drag the tiles into the order you like and hide the ones you do not need.')">
    <template v-if="!editing">
      <Button :label="__('Customise')" data-testid="dash-customise" @click="startEdit" />
      <Tip :text="__('Drag the tiles into the order you like, hide the ones you do not need, and save the layout for yourself or for a whole role.')" />
    </template>
    <template v-else>
      <Button variant="solid" :label="__('Save for me')" :loading="saving" data-testid="dash-save" @click="save('User')" />
      <template v-if="canRole">
        <select v-model="role" class="rounded border-gray-300 py-1 text-base" :aria-label="__('Role')" data-testid="dash-role">
          <option v-for="r in boot.roles" :key="r" :value="r">{{ r }}</option>
        </select>
        <Button :label="__('Save for this role')" :loading="saving" data-testid="dash-save-role" @click="save('Role')" />
      </template>
      <Button :label="__('Reset')" data-testid="dash-reset" @click="reset" />
      <Button variant="ghost" :label="__('Cancel')" data-testid="dash-cancel" @click="cancel" />
    </template>
  </PageHeader>
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="dashboard">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="dash-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="dash-message">{{ message }}</div>
    <p v-if="editing" class="mb-3 text-ink-gray-6" data-testid="dash-edit-hint">{{ __('Drag a tile to move it. Use the eye to hide or show it.') }}</p>
    <p v-else-if="layout.source !== 'default'" class="mb-2 text-xs text-ink-gray-5" data-testid="dash-source">
      {{ layout.source === 'user' ? __('Showing your own layout.') : __('Showing the layout set for your role.') }}
    </p>

    <div v-if="kpis && board" class="grid grid-cols-2 gap-3 md:grid-cols-4" data-testid="dash-grid">
      <div
        v-for="t in shown"
        :key="t.key"
        :class="[t.key.startsWith('kpi_') ? 'col-span-1' : 'col-span-2', 'rounded border', editing && 'cursor-move border-dashed', t.hidden && 'opacity-40']"
        :draggable="editing"
        :data-testid="`tile-${t.key}`"
        @dragstart="drag = t.key"
        @dragover.prevent
        @drop.prevent="drop(t.key)"
      >
        <div v-if="editing" class="flex items-center justify-between border-b bg-surface-gray-1 px-2 py-1 text-xs text-ink-gray-6">
          <span aria-hidden="true">⠿ {{ label(t.key) }}</span>
          <span class="flex gap-1">
            <button class="px-1" :aria-label="__('Move earlier')" @click="move(t.key, -1)">↑</button>
            <button class="px-1" :aria-label="__('Move later')" @click="move(t.key, 1)">↓</button>
            <button class="px-1" :aria-label="t.hidden ? __('Show') : __('Hide')" :data-testid="`hide-${t.key}`" @click="t.hidden = t.hidden ? 0 : 1">{{ t.hidden ? '🚫' : '👁' }}</button>
          </span>
        </div>
        <template v-if="t.key.startsWith('kpi_')">
          <div class="p-3">
            <div class="text-xs text-ink-gray-5">{{ label(t.key) }}</div>
            <div class="text-xl font-semibold" :data-testid="`kpi-${t.key.slice(4)}`">{{ kpiValue(t.key) }}</div>
          </div>
        </template>
        <section v-else>
          <h3 class="border-b px-3 py-2 font-medium">{{ label(t.key) }} ({{ rows(t.key).length }})</h3>
          <p v-if="!rows(t.key).length" class="px-3 py-2 text-ink-gray-5">{{ __('Nothing here') }}</p>
          <ul class="divide-y">
            <li v-for="b in rows(t.key)" :key="b.name" class="px-3 py-2">
              <router-link :to="`/bookings/${b.name}`" class="text-ink-blue-3 hover:underline">{{ b.name }}</router-link>
              <span class="ml-2 text-ink-gray-6">{{ b.customer }}</span>
            </li>
          </ul>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { boot } from '../boot'
import PageHeader from '../components/PageHeader.vue'
import Tip from '../components/Tip.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const kpis = ref(null)
const board = ref(null)
const error = ref('')
const message = ref('')
const layout = ref({ tiles: [], catalogue: [], source: 'default' })
const draft = ref([])
const editing = ref(false)
const saving = ref(false)
const drag = ref('')
const role = ref((boot.roles || []).includes('Rental Agent') ? 'Rental Agent' : boot.roles?.[0] || '')
const canRole = computed(() => (boot.roles || []).some((r) => r === 'Rental Admin' || r === 'Rental Manager' || r === 'System Manager'))

const KPI = { kpi_active: 'active_bookings', kpi_out: 'checked_out', kpi_overdue: 'overdue_returns', kpi_revenue: 'revenue_this_month' }
const BOARD = { board_arrivals: 'arrivals', board_departures: 'departures', board_in_house: 'in_house', board_overdue: 'overdue' }
const names = computed(() => Object.fromEntries(layout.value.catalogue.map((c) => [c.key, c.label])))
const label = (k) => names.value[k] || k
const kpiValue = (k) => kpis.value[KPI[k]]
const rows = (k) => board.value[BOARD[k]] || []

// Hidden tiles stay visible (dimmed) while editing so they can be switched back on.
const shown = computed(() => (editing.value ? draft.value : layout.value.tiles.filter((t) => !t.hidden)))

function startEdit() {
  draft.value = layout.value.tiles.map((t) => ({ ...t }))
  editing.value = true
  message.value = ''
}
function cancel() {
  editing.value = false
}
function move(key, delta) {
  const i = draft.value.findIndex((t) => t.key === key)
  const j = i + delta
  if (i < 0 || j < 0 || j >= draft.value.length) return
  const [t] = draft.value.splice(i, 1)
  draft.value.splice(j, 0, t)
}
function drop(target) {
  const from = draft.value.findIndex((t) => t.key === drag.value)
  const to = draft.value.findIndex((t) => t.key === target)
  drag.value = ''
  if (from < 0 || to < 0 || from === to) return
  const [t] = draft.value.splice(from, 1)
  draft.value.splice(to, 0, t)
}
async function save(scope) {
  saving.value = true
  error.value = ''
  try {
    layout.value = await api('dashboard.save_layout', { tiles: JSON.stringify(draft.value), scope, ...(scope === 'Role' ? { role: role.value } : {}) })
    editing.value = false
    message.value = scope === 'Role' ? __('Saved for everyone with the role {0}', [role.value]) : __('Saved')
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    saving.value = false
  }
}
async function reset() {
  error.value = ''
  try {
    layout.value = await api('dashboard.reset_layout')
    editing.value = false
    message.value = __('Your own layout was removed')
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
}

onMounted(async () => {
  try {
    ;[kpis.value, board.value, layout.value] = await Promise.all([api('dashboard.kpis'), api('dashboard.today'), api('dashboard.layout')])
  } catch (e) {
    error.value = e.message
  }
})
</script>
