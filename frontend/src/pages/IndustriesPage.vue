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
        <option v-for="c in categories" :key="c" :value="c">{{ c }}</option>
      </select>
      <span class="text-ink-gray-5" data-testid="in-count">{{ __('{0} industries').replace('{0}', shown.length) }}</span>
      <span class="flex-1" />
      <Button :label="__('Select all shown')" @click="selectShown" />
      <Button
        variant="solid"
        :label="__('Install selected')"
        :disabled="!picked.size"
        :loading="installing"
        data-testid="in-install"
        @click="install"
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
              {{ i.category }} · {{ i.mode === 'Service' ? __('Service') : __('Resource') }} · {{ i.time_unit }}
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
const categories = ref([])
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

async function load() {
  try {
    const r = await api('setup.industry_catalogue')
    industries.value = r.industries
    categories.value = r.categories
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

async function install() {
  installing.value = true
  error.value = ''
  message.value = ''
  try {
    const created = await api('setup.install_industries', { keys: JSON.stringify([...picked.value]) })
    message.value = __('Installed {0} industries').replace('{0}', created.length)
    picked.value = new Set()
    await load()
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Install failed')
  } finally {
    installing.value = false
  }
}

onMounted(load)
</script>
