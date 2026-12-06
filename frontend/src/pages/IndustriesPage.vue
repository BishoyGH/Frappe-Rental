<template>
  <PageHeader
    :title="__('Industries')"
    icon="🏷️"
    :hint="__('Ready-made kinds of rental. Open What you get on a card to see what installing it creates before you choose it.')"
  />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3">
    <p class="mb-3 max-w-3xl text-ink-gray-6">
      {{ __('Pick the kinds of rental you offer. Each one sets up a rental type with its details, deposit, terms and handover checklist. Types you already have are never changed.') }}
    </p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="in-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="in-message">{{ message }}</div>

    <ul class="mb-3 flex flex-wrap gap-2" data-testid="in-groups" :aria-label="__('Groups')">
      <li v-for="g in groups" :key="g.category">
        <button
          type="button"
          class="flex items-center gap-1.5 rounded border px-2.5 py-1 text-sm"
          :class="category === g.category ? 'border-ink-gray-8 bg-surface-gray-2' : 'bg-white'"
          :aria-pressed="category === g.category"
          data-testid="in-group"
          @click="category = category === g.category ? '' : g.category"
        >
          <component :is="presetIcon(g.icon)" class="h-4 w-4" aria-hidden="true" />
          {{ g.label }}
          <span class="text-xs text-ink-gray-5">{{ g.installed }}/{{ g.count }}</span>
        </button>
      </li>
    </ul>

    <div class="mb-3 flex flex-wrap items-center gap-2">
      <input
        v-model="search"
        type="search"
        :placeholder="__('Search industries')"
        :aria-label="__('Search industries')"
        class="w-64 rounded border-gray-300 py-1 text-base"
        data-testid="in-search"
      />
      <select v-model="category" :aria-label="__('Category')" class="rounded border-gray-300 py-1 text-base" data-testid="in-category">
        <option value="">{{ __('All categories') }}</option>
        <option v-for="g in groups" :key="g.category" :value="g.category">{{ g.label }}</option>
      </select>
      <span class="text-ink-gray-5" data-testid="in-count">{{ __('{0} industries').replace('{0}', shown.length) }}</span>
      <span class="flex-1" />
      <Button :label="__('Select all shown')" @click="selectShown" />
      <label class="flex items-center gap-1 text-sm">
        <input v-model="samplePrices" type="checkbox" data-testid="in-sample" />
        {{ __('Add a sample item with a sample price') }}
      </label>
      <Button :label="__('Preview')" :disabled="!picked.size && !category" data-testid="in-preview" @click="showPreview" />
      <Button
        variant="solid"
        :label="__('Install selected')"
        :disabled="!picked.size"
        :loading="installing"
        data-testid="in-install"
        @click="install"
      />
    </div>

    <section v-if="preview" class="mb-3 rounded border bg-surface-gray-1 p-3" data-testid="in-preview-panel">
      <h2 class="font-medium">{{ __('Before you install') }}</h2>
      <p class="text-sm text-ink-gray-6" data-testid="in-preview-totals">
        {{ __('{0} new types, {1} ready clauses, {2} extra details, {3} checklist steps. {4} already installed and left as they are.')
          .replace('{0}', preview.totals.types).replace('{1}', preview.totals.clauses).replace('{2}', preview.totals.fields)
          .replace('{3}', preview.totals.checklist).replace('{4}', preview.totals.skipped) }}
      </p>
      <ul class="mt-2 max-h-56 overflow-auto text-sm">
        <li v-for="p in preview.presets" :key="p.key" class="flex items-start gap-2 py-1">
          <component :is="presetIcon(p.icon)" class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            <span class="font-medium">{{ p.name }}</span>
            <span class="ms-1 text-xs" :class="p.status === 'installed' ? 'text-ink-gray-5' : 'text-green-800'">
              {{ p.status === 'installed' ? __('Installed') : __('New') }}
            </span>
            <span class="block text-xs text-ink-gray-6">{{ p.blurb.join(' ') }}</span>
          </span>
        </li>
      </ul>
      <div class="mt-2 flex gap-2">
        <Button variant="solid" :label="__('Install these')" :loading="installing" data-testid="in-preview-install" @click="installPreview" />
        <Button :label="__('Close')" @click="preview = null" />
      </div>
    </section>

    <div v-if="installedShown.length" class="mb-3 flex flex-wrap items-center gap-2 text-sm" data-testid="in-manage">
      <span class="text-ink-gray-6">{{ __('{0} installed in this view').replace('{0}', installedShown.length) }}</span>
      <Button :label="__('Update installed')" data-testid="in-update" @click="updateInstalled" />
      <Button
        :label="confirmRemove ? __('Click again to remove') : __('Remove unused')"
        :variant="confirmRemove ? 'solid' : 'subtle'"
        :theme="confirmRemove ? 'red' : 'gray'"
        data-testid="in-uninstall"
        @click="uninstallInstalled"
      />
    </div>

    <ul class="grid gap-2 sm:grid-cols-2 xl:grid-cols-3" data-testid="in-list">
      <li
        v-for="i in shown"
        :key="i.key"
        class="rounded border p-3"
        :class="i.installed ? 'bg-surface-gray-1 text-ink-gray-6' : ''"
        data-testid="in-card"
      >
        <label class="flex items-start gap-2">
          <input
            type="checkbox"
            class="mt-1"
            :disabled="i.installed"
            :checked="picked.has(i.key)"
            :aria-label="i.name"
            @change="toggle(i.key)"
          />
          <span class="min-w-0 flex-1">
            <span class="flex items-center gap-2">
              <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-surface-gray-2 text-ink-gray-7" aria-hidden="true" data-testid="in-icon">
                <component :is="presetIcon(i.icon)" class="h-5 w-5" />
              </span>
              <span class="font-medium">{{ i.name }}</span>
              <span v-if="i.installed" class="rounded bg-green-100 px-1.5 text-xs text-green-800">{{ __('Installed') }}</span>
            </span>
            <span class="block text-xs text-ink-gray-5">
              {{ i.category_label }} · {{ i.mode === 'Service' ? __('Service') : __('Resource') }} · {{ i.time_unit }}
              <template v-if="i.deposit_percent"> · {{ __('Deposit {0}%').replace('{0}', i.deposit_percent) }}</template>
              <template v-if="i.requires_contract"> · {{ __('Contract') }}</template>
            </span>
            <span v-if="i.fields.length" class="mt-1 block text-xs text-ink-gray-6">{{ i.fields.join(', ') }}</span>
          </span>
        </label>
        <details class="ms-6 mt-1 text-xs text-ink-gray-7" data-testid="in-blurb">
          <summary class="cursor-pointer text-ink-gray-6">{{ __('What you get') }}</summary>
          <ul class="ms-4 mt-1 list-disc">
            <li v-for="line in i.blurb" :key="line">{{ line }}</li>
          </ul>
        </details>
      </li>
    </ul>
    <p v-if="!shown.length" class="text-ink-gray-5" data-testid="in-empty">{{ __('No industries match.') }}</p>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { presetIcon } from '../lib/presetIcons'
import { __ } from '../lib/translate'

const industries = ref([])
const groups = ref([])
const preview = ref(null)
const samplePrices = ref(false)
const confirmRemove = ref(false)
const search = ref('')
const category = ref('')
const picked = ref(new Set())
const installing = ref(false)
const error = ref('')
const message = ref('')

const shown = computed(() => {
  const needle = search.value.trim().toLowerCase()
  return industries.value.filter(
    (i) =>
      (!category.value || i.category === category.value) &&
      (!needle || `${i.name} ${i.category} ${i.unit_word}`.toLowerCase().includes(needle)),
  )
})

const installedShown = computed(() => shown.value.filter((i) => i.installed))

function pickedKeys() {
  return picked.value.size ? [...picked.value] : shown.value.filter((i) => !i.installed).map((i) => i.key)
}

async function load() {
  try {
    const r = await api('setup.industry_catalogue')
    industries.value = r.industries
    groups.value = r.groups
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Could not load industries')
  }
}

function toggle(key) {
  const next = new Set(picked.value)
  next.has(key) ? next.delete(key) : next.add(key)
  picked.value = next
}

function selectShown() {
  picked.value = new Set([...picked.value, ...shown.value.filter((i) => !i.installed).map((i) => i.key)])
}

async function showPreview() {
  error.value = ''
  try {
    preview.value = await api('setup.industry_preview', { keys: JSON.stringify(pickedKeys()) })
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Could not load the preview')
  }
}

async function installPreview() {
  picked.value = new Set(preview.value.presets.filter((p) => p.status === 'new').map((p) => p.key))
  await install()
}

async function updateInstalled() {
  error.value = ''
  try {
    const r = await api('setup.update_industries', { keys: JSON.stringify(installedShown.value.map((i) => i.key)) })
    const n = Object.values(r).reduce((a, b) => a + b.length, 0)
    message.value = n ? __('Added {0} missing items to installed types').replace('{0}', n) : __('Everything is up to date')
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Update failed')
  }
}

async function uninstallInstalled() {
  error.value = ''
  if (!confirmRemove.value) {
    confirmRemove.value = true
    setTimeout(() => (confirmRemove.value = false), 5000)
    return
  }
  confirmRemove.value = false
  try {
    const r = await api('setup.uninstall_industries', { keys: JSON.stringify(installedShown.value.map((i) => i.key)) })
    message.value = __('Removed {0}, kept {1} that are in use').replace('{0}', r.removed.length).replace('{1}', r.kept.length)
    await load()
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Remove failed')
  }
}

async function install() {
  installing.value = true
  error.value = ''
  message.value = ''
  try {
    const created = await api('setup.install_industries', {
      keys: JSON.stringify([...picked.value]),
      sample_prices: samplePrices.value ? 1 : 0,
    })
    message.value = __('Installed {0} industries').replace('{0}', created.length)
    picked.value = new Set()
    preview.value = null
    await load()
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Install failed')
  } finally {
    installing.value = false
  }
}

onMounted(load)
</script>
