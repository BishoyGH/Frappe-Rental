<template>
  <PageHeader :title="__('Machines')" icon="🖨️" :hint="__('Printer and copier setup: the brands and models you rent out, the spare parts and the ERPNext Item each one is issued as, and the text on invoice lines.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="machines">
    <div class="mb-3 flex gap-2" role="tablist">
      <Button v-for="t in tabs" :key="t.id" :label="t.label" :variant="tab === t.id ? 'solid' : 'subtle'" :data-testid="'mc-tab-' + t.id" @click="tab = t.id" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="mc-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="mc-message">{{ message }}</div>

    <section v-if="tab === 'brands'" data-testid="mc-brands">
      <p class="mb-3 max-w-3xl text-ink-gray-6">{{ __('Pick the brand and model on a machine and its print type (colour or black and white) is filled in. Add your own brand or model any time.') }}</p>
      <div class="mb-4 flex flex-wrap items-end gap-2 rounded border p-3" data-testid="mc-new-brand">
        <FormControl v-model="nb.name" :label="__('Brand')" placeholder="Develop" data-testid="mc-brand-name" />
        <FormControl v-model="nb.name_ar" :label="__('Brand (Arabic)')" data-testid="mc-brand-ar" />
        <FormControl v-model="nb.model" :label="__('First model (optional)')" data-testid="mc-brand-model" />
        <FormControl v-model="nb.print_type" type="select" :label="__('Print type')" :options="printTypes" data-testid="mc-brand-type" />
        <Button variant="solid" :label="__('Add brand')" :loading="busy" data-testid="mc-brand-add" @click="addBrand" />
      </div>
      <table class="w-full max-w-4xl border-collapse">
        <thead><tr><th v-for="h in ['Brand', 'Models', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="b in brands" :key="b.name" data-testid="mc-brand-row">
            <td :class="td">{{ lang === 'ar' && b.brand_name_ar ? b.brand_name_ar : b.brand_name }}</td>
            <td :class="td">
              <span v-for="m in b.models" :key="m.model_name" class="me-1.5 inline-flex items-center gap-1 rounded bg-surface-gray-2 px-1.5 py-0.5 text-sm">
                {{ m.model_name }}<Badge v-if="m.print_type" :label="__(m.print_type)" :theme="m.print_type === 'Colour' ? 'blue' : 'gray'" />
              </span>
              <span v-if="!b.models.length" class="text-ink-gray-5">-</span>
            </td>
            <td :class="td">
              <div class="flex items-center gap-1">
                <input v-model="modelDraft[b.name]" :aria-label="__('Model')" :placeholder="__('Model')" class="w-36 rounded border-gray-300 py-1 text-sm" />
                <select v-model="modelType[b.name]" :aria-label="__('Print type')" class="rounded border-gray-300 py-1 text-sm">
                  <option v-for="p in printTypes" :key="p.value" :value="p.value">{{ p.label }}</option>
                </select>
                <Button :label="__('Add model')" @click="addModel(b)" />
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-if="tab === 'parts'" data-testid="mc-parts">
      <p class="mb-3 max-w-3xl text-ink-gray-6">{{ __('Each part is issued from stock as an ERPNext Item. Type the Item code of the part you already stock, or make an Item with one click. Mapped parts can be used on visits and tasks.') }}</p>
      <div class="mb-3 flex items-end gap-3">
        <FormControl v-model="partFilter" type="select" :label="__('Machines')" :options="partFilters" data-testid="mc-part-filter" @update:model-value="loadParts" />
      </div>
      <table class="w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Part', 'Category', 'For machines', 'ERPNext Item', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="p in parts" :key="p.name" data-testid="mc-part-row">
            <td :class="td">{{ lang === 'ar' && p.part_name_ar ? p.part_name_ar : p.part_name }}</td>
            <td :class="td">{{ __(p.category) }}</td>
            <td :class="td"><Badge :label="__(p.print_type)" :theme="p.print_type === 'Colour' ? 'blue' : 'gray'" /></td>
            <td :class="td">
              <input v-model="itemDraft[p.name]" :aria-label="__('ERPNext Item')" :placeholder="__('Item code')" class="w-48 rounded border-gray-300 py-1 text-sm" data-testid="mc-part-item" />
            </td>
            <td :class="td">
              <div class="flex gap-1">
                <Button :label="__('Save')" data-testid="mc-part-save" @click="mapPart(p)" />
                <Button v-if="!p.item_code" variant="subtle" :label="__('Make Item')" data-testid="mc-part-make" @click="makeItem(p)" />
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-if="tab === 'text'" data-testid="mc-text">
      <p class="mb-3 max-w-3xl text-ink-gray-6">{{ __('Write the text of an invoice line once, with placeholders in curly braces. A contract or a rental type can use its own text; this one is the default for all rentals and subscriptions. Leave it empty to keep the built-in text.') }}</p>
      <div v-for="k in kinds" :key="k.id" class="mb-6 max-w-3xl rounded border p-3" :data-testid="'mc-text-' + k.id">
        <h2 class="mb-1 font-semibold">{{ k.label }}</h2>
        <textarea v-model="texts[k.id].template" rows="2" class="w-full rounded border-gray-300 text-base" :aria-label="k.label" :data-testid="'mc-text-input-' + k.id" @input="preview(k.id)" />
        <div class="my-1.5 flex flex-wrap gap-1" :aria-label="__('Placeholders')">
          <button v-for="p in texts[k.id].placeholders" :key="p.name" type="button" class="rounded bg-surface-gray-2 px-1.5 py-0.5 text-sm hover:bg-surface-gray-3" :title="p.label + ': ' + p.sample" :data-testid="'mc-ph-' + k.id + '-' + p.name" @click="insert(k.id, p.name)">{{ '{' + p.name + '}' }}</button>
        </div>
        <div class="rounded bg-surface-gray-1 p-2 text-sm" :data-testid="'mc-preview-' + k.id">
          <span class="text-ink-gray-5">{{ __('Preview') }}:</span> {{ texts[k.id].preview || '-' }}
          <div v-if="texts[k.id].unknown.length" class="mt-1 text-red-700">{{ __('Unknown placeholders') }}: {{ texts[k.id].unknown.map((u) => '{' + u + '}').join(' ') }}</div>
        </div>
        <div class="mt-2 flex gap-2">
          <Button variant="solid" :label="__('Save')" :loading="busy" :data-testid="'mc-text-save-' + k.id" @click="saveText(k.id)" />
          <Button :label="__('Start from the built-in wording')" @click="useDefault(k.id)" />
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7 align-top'
const lang = document.documentElement.lang?.slice(0, 2) || 'en'
const tabs = computed(() => [
  { id: 'brands', label: __('Brands and models') },
  { id: 'parts', label: __('Spare parts') },
  { id: 'text', label: __('Invoice line text') },
])
const kinds = computed(() => [
  { id: 'rent', label: __('Rent line') },
  { id: 'overage', label: __('Over-use line (extra copies)') },
])
const printTypes = computed(() => [
  { label: '-', value: '' },
  { label: __('Mono'), value: 'Mono' },
  { label: __('Colour'), value: 'Colour' },
])
const partFilters = computed(() => [
  { label: __('All'), value: '' },
  { label: __('Colour'), value: 'Colour' },
  { label: __('Mono'), value: 'Mono' },
])

const tab = ref('brands')
const error = ref('')
const message = ref('')
const busy = ref(false)
const brands = ref([])
const nb = reactive({ name: '', name_ar: '', model: '', print_type: '' })
const modelDraft = reactive({})
const modelType = reactive({})
const parts = ref([])
const partFilter = ref('')
const itemDraft = reactive({})
const texts = reactive({
  rent: { template: '', placeholders: [], preview: '', unknown: [], default: '' },
  overage: { template: '', placeholders: [], preview: '', unknown: [], default: '' },
})

function fail(e) {
  error.value = e.messages?.[0] || e.message
  message.value = ''
}
function ok(text) {
  message.value = text
  error.value = ''
}

async function loadBrands() {
  brands.value = await api('machines.brands')
}
async function addBrand() {
  busy.value = true
  try {
    const models = nb.model ? [{ model_name: nb.model, print_type: nb.print_type || null }] : []
    await api('machines.add_brand', { brand_name: nb.name, brand_name_ar: nb.name_ar || null, models: JSON.stringify(models) })
    ok(__('Brand added'))
    Object.assign(nb, { name: '', name_ar: '', model: '', print_type: '' })
    await loadBrands()
  } catch (e) {
    fail(e)
  }
  busy.value = false
}
async function addModel(b) {
  try {
    await api('machines.add_model', { brand: b.name, model_name: modelDraft[b.name], print_type: modelType[b.name] || null })
    modelDraft[b.name] = ''
    ok(__('Model added'))
    await loadBrands()
  } catch (e) {
    fail(e)
  }
}

async function loadParts() {
  parts.value = await api('machines.parts', { print_type: partFilter.value || null })
  for (const p of parts.value) itemDraft[p.name] = p.item_code || ''
}
async function mapPart(p) {
  try {
    await api('machines.map_part', { part: p.name, item_code: itemDraft[p.name] || null })
    ok(__('Saved'))
    await loadParts()
  } catch (e) {
    fail(e)
  }
}
async function makeItem(p) {
  try {
    const r = await api('machines.create_part_item', { part: p.name })
    ok(__('Item {0} made and mapped').replace('{0}', r.item_code))
    await loadParts()
  } catch (e) {
    fail(e)
  }
}

async function loadText() {
  const data = await api('machines.line_text_settings')
  for (const k of ['rent', 'overage']) {
    Object.assign(texts[k], data[k])
    await preview(k)
  }
}
async function preview(k) {
  const r = await api('machines.preview_line_text', { kind: k, template: texts[k].template })
  texts[k].preview = r.text
  texts[k].unknown = r.unknown
}
function insert(k, name) {
  texts[k].template = `${texts[k].template}${texts[k].template && !texts[k].template.endsWith(' ') ? ' ' : ''}{${name}}`
  preview(k)
}
function useDefault(k) {
  texts[k].template = texts[k].default
  preview(k)
}
async function saveText(k) {
  busy.value = true
  try {
    await api('machines.save_line_text', { kind: k, template: texts[k].template })
    ok(__('Saved'))
  } catch (e) {
    fail(e)
  }
  busy.value = false
}

onMounted(async () => {
  try {
    await Promise.all([loadBrands(), loadParts(), loadText()])
  } catch (e) {
    fail(e)
  }
})
</script>
