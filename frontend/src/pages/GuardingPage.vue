<template>
  <PageHeader :title="__('Guarding')" icon="🛡️" :hint="__('Security guarding: who stands at which post, shift by shift. Add your guards with their licence dates, add the posts you guard, then build the roster. Check-in works offline and is sent when the phone is back online.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="guarding">
    <div class="mb-3 flex flex-wrap gap-2" role="tablist">
      <Button v-for="t in tabs" :key="t.id" :label="t.label" :variant="tab === t.id ? 'solid' : 'subtle'" :data-testid="'gd-tab-' + t.id" @click="tab = t.id" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="gd-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="gd-message">{{ message }}</div>

    <!-- Today -->
    <section v-if="tab === 'today'" data-testid="gd-today">
      <div class="mb-3 flex flex-wrap items-end gap-2">
        <FormControl v-model="day" type="date" :label="__('Day')" data-testid="gd-day" @change="load" />
      </div>
      <div v-if="expiring.length" class="mb-3 rounded border border-amber-300 bg-amber-50 p-2.5" data-testid="gd-expiring">
        <b>{{ __('Certificates ending soon') }}</b>
        <div v-for="(e, i) in expiring" :key="i" :class="e.expired ? 'text-red-700' : ''">{{ e.guard_name }} · {{ e.what }} · {{ fmtDate(e.expires_on) }}</div>
      </div>
      <div v-if="board.overtime.length" class="mb-3 rounded border p-2.5" data-testid="gd-overtime">
        <b>{{ __('Overtime this week') }}</b>
        <div v-for="o in board.overtime" :key="o.guard">{{ guardName(o.guard) }} · +{{ o.extra }} {{ __('hours') }}</div>
      </div>
      <p v-if="loaded && !board.posts.length" class="text-ink-gray-5" data-testid="gd-empty">{{ __('No posts yet. Add one in the Posts tab.') }}</p>
      <div v-for="p in board.posts" :key="p.post" class="mb-4 rounded border p-3" data-testid="gd-post">
        <div class="mb-1 font-semibold">{{ p.post_name }}<span class="ms-2 text-sm font-normal text-ink-gray-5">{{ p.shift_hours }} {{ __('hour shifts') }}</span></div>
        <p v-if="p.instructions" class="mb-2 text-sm text-ink-gray-5">{{ p.instructions }}</p>
        <div v-for="c in p.coverage" :key="c.shift_type" class="mb-2" data-testid="gd-cover">
          <div class="flex items-center gap-2">
            <span class="font-medium">{{ __(c.shift_type) }}</span>
            <Badge :label="c.filled + ' / ' + c.required" :theme="c.shortfall ? 'red' : 'green'" />
            <span v-if="c.shortfall" class="text-sm text-red-700">{{ __('Short by') }} {{ c.shortfall }}</span>
          </div>
          <div v-for="s in c.shifts" :key="s.name" class="flex flex-wrap items-center gap-2 border-b py-1.5" data-testid="gd-shift">
            <span class="min-w-40 flex-1">{{ s.guard_name || __('Nobody yet') }}<span v-if="s.replaces" class="ms-1 text-sm text-ink-gray-5">({{ __('covering') }} {{ guardName(s.replaces) }})</span><span v-if="s.late_minutes > 10" class="ms-1 text-sm text-red-700">{{ s.late_minutes }} {{ __('min late') }}</span></span>
            <Badge :label="__(s.status)" :theme="s.status === 'Done' ? 'green' : s.status === 'Absent' ? 'red' : s.status === 'Checked in' ? 'blue' : 'gray'" />
            <Button v-if="s.status === 'Planned' && s.guard" :label="__('Check in')" size="sm" data-testid="gd-checkin" @click="checkIn(s)" />
            <template v-if="s.status === 'Checked in'">
              <FormControl v-model="logs[s.name]" :placeholder="__('Post log')" data-testid="gd-log" />
              <Button :label="__('Check out')" size="sm" data-testid="gd-checkout" @click="checkOut(s)" />
            </template>
            <template v-if="s.status === 'Planned' || s.status === 'Absent'">
              <FormControl v-model="cover[s.name]" type="select" :options="guardOptions" :label="__('Guard')" data-testid="gd-cover-pick" />
              <Button :label="s.guard ? __('Replace') : __('Assign')" size="sm" data-testid="gd-replace" @click="replace(s)" />
            </template>
          </div>
        </div>
      </div>
    </section>

    <!-- Roster -->
    <section v-if="tab === 'roster'" data-testid="gd-roster">
      <p class="mb-2 text-ink-gray-5">{{ __('Fill a post for several days at once. Guards with a valid licence are taken in turn, nobody works two shifts at the same time or seven days running. Run it again any time: only empty slots are added.') }}</p>
      <div class="flex flex-wrap items-end gap-2 rounded border p-3">
        <FormControl v-model="gen.post" type="select" :label="__('Post')" :options="postOptions" data-testid="gd-gen-post" />
        <FormControl v-model="gen.start" type="date" :label="__('From')" data-testid="gd-gen-start" />
        <FormControl v-model="gen.days" type="number" :label="__('Days')" data-testid="gd-gen-days" />
        <label class="flex items-center gap-1 pb-2 text-sm"><input v-model="gen.rotate" type="checkbox" /> {{ __('Rotate guards') }}</label>
        <Button :label="__('Build roster')" variant="solid" :loading="busy" data-testid="gd-gen-go" @click="generate" />
      </div>
    </section>

    <!-- Guards -->
    <section v-if="tab === 'guards'" data-testid="gd-guards">
      <div class="mb-4 flex flex-wrap items-end gap-2 rounded border p-3" data-testid="gd-new-guard">
        <FormControl v-model="ng.guard_name" :label="__('Name')" data-testid="gd-g-name" />
        <FormControl v-model="ng.role_title" type="select" :label="__('Role')" :options="roles" />
        <FormControl v-model="ng.licence_expiry" type="date" :label="__('Licence expires')" data-testid="gd-g-licence" />
        <FormControl v-model="ng.training_expiry" type="date" :label="__('Training certificate expires')" data-testid="gd-g-training" />
        <FormControl v-model="ng.medical_expiry" type="date" :label="__('Medical fitness expires')" data-testid="gd-g-medical" />
        <FormControl v-model="ng.rate" type="number" :label="__('Own rate (empty = the post rate)')" data-testid="gd-g-rate" />
        <FormControl v-model="ng.employee" :label="__('Employee ID (hours go to a Timesheet)')" data-testid="gd-g-employee" />
        <Button :label="__('Add guard')" variant="solid" :loading="busy" data-testid="gd-g-save" @click="addGuard" />
      </div>
      <table v-if="guards.length" class="w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Guard', 'Licence', 'Training', 'Medical', 'Own rate', 'Equipment', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <template v-for="g in guards" :key="g.name">
            <tr data-testid="gd-guard-row">
              <td :class="td">{{ g.guard_name }}<span class="block text-sm text-ink-gray-5">{{ __(g.role_title) }}</span><span v-for="(p, i) in g.problems" :key="i" class="block text-sm text-red-700" data-testid="gd-problem">{{ p }}</span></td>
              <td :class="td">{{ g.licence_expiry ? fmtDate(g.licence_expiry) : '-' }}</td>
              <td :class="td">{{ g.training_expiry ? fmtDate(g.training_expiry) : '-' }}</td>
              <td :class="td">{{ g.medical_expiry ? fmtDate(g.medical_expiry) : '-' }}</td>
              <td :class="td" data-testid="gd-g-rate-cell">{{ g.rate || '-' }}</td>
              <td :class="td">{{ g.equipment.map((e) => e.item_name).join(', ') || '-' }}</td>
              <td :class="td"><Button :label="open === g.name ? __('Close') : __('Equipment')" size="sm" data-testid="gd-equip-open" @click="open = open === g.name ? '' : g.name" /></td>
            </tr>
            <tr v-if="open === g.name" data-testid="gd-equip">
              <td colspan="7" class="border-b bg-surface-gray-1 px-2.5 py-3">
                <div v-for="e in g.equipment" :key="e.name" class="flex flex-wrap items-center gap-2 py-1">
                  <span class="flex-1">{{ e.item_name }} × {{ e.quantity }} <span v-if="e.serial_no" class="text-ink-gray-5">#{{ e.serial_no }}</span> · {{ fmtDate(e.issued_on) }}</span>
                  <Button :label="__('Returned')" size="sm" data-testid="gd-equip-return" @click="giveBack(e)" />
                  <Button :label="__('Lost')" size="sm" @click="giveBack(e, 'Lost')" />
                </div>
                <div class="mt-2 flex flex-wrap items-end gap-2">
                  <FormControl v-model="eq.item" :label="__('Item')" :placeholder="__('Radio, uniform, torch')" data-testid="gd-equip-item" />
                  <FormControl v-model="eq.serial_no" :label="__('Serial number')" />
                  <Button :label="__('Issue')" variant="solid" data-testid="gd-equip-issue" @click="issue(g)" />
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </section>

    <!-- Posts -->
    <section v-if="tab === 'posts'" data-testid="gd-posts">
      <div class="mb-4 flex flex-wrap items-end gap-2 rounded border p-3" data-testid="gd-new-post">
        <FormControl v-model="np.post_name" :label="__('Post')" data-testid="gd-p-name" />
        <FormControl v-model="np.contract" :label="__('Contract')" placeholder="RC-2026-00001" />
        <FormControl v-model="np.shift_hours" type="select" :label="__('Shift length (hours)')" :options="['8', '12']" />
        <FormControl v-model="np.day_headcount" type="number" :label="__('Guards per day shift')" data-testid="gd-p-day" />
        <FormControl v-model="np.night_headcount" type="number" :label="__('Guards per night shift')" data-testid="gd-p-night" />
        <FormControl v-model="np.instructions" :label="__('Post instructions')" />
        <FormControl v-model="np.billing_basis" type="select" :label="__('Billing basis')" :options="[{ label: __('Per shift'), value: 'Per shift' }, { label: __('Per hour'), value: 'Per hour' }]" data-testid="gd-p-basis" />
        <FormControl v-model="np.rate" type="number" :label="__('Rate')" data-testid="gd-p-rate" />
        <FormControl v-model="np.night_premium_percent" type="number" :label="__('Night premium %')" data-testid="gd-p-night-pct" />
        <FormControl v-model="np.overtime_premium_percent" type="number" :label="__('Overtime premium %')" />
        <FormControl v-model="np.shortfall_credit_percent" type="number" :label="__('Shortfall credit %')" data-testid="gd-p-short" />
        <Button :label="__('Add post')" variant="solid" :loading="busy" data-testid="gd-p-save" @click="addPost" />
      </div>
      <table v-if="posts.length" class="w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Post', 'Customer', 'Contract', 'Shift', 'Guards (day / night)', 'Rate']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="p in posts" :key="p.name" data-testid="gd-post-row">
            <td :class="td">{{ p.post_name }}</td><td :class="td">{{ p.customer || '-' }}</td><td :class="td">{{ p.contract || '-' }}</td>
            <td :class="td">{{ p.shift_hours }} {{ __('hours') }}</td><td :class="td">{{ p.day_headcount }} / {{ p.night_headcount }}</td><td :class="td">{{ p.rate ? p.rate + ' ' + __(p.billing_basis) : '-' }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- Billing -->
    <section v-if="tab === 'billing'" data-testid="gd-billing">
      <p class="mb-2 text-ink-gray-5">{{ __('Worked shifts are billed per finished month, once, on the contract of the post. Night and holiday premium and overtime are added. Every place the post promised but nobody filled is taken off as a shortfall credit.') }}</p>
      <div class="mb-3 flex flex-wrap items-end gap-2 rounded border p-3">
        <FormControl v-model="bill.post" type="select" :label="__('Post')" :options="postOptions" data-testid="gd-b-post" />
        <FormControl v-model="bill.start" type="date" :label="__('From')" data-testid="gd-b-start" />
        <FormControl v-model="bill.end" type="date" :label="__('To')" data-testid="gd-b-end" />
        <Button :label="__('Preview')" :loading="busy" data-testid="gd-b-preview" @click="previewBill" />
        <Button :label="__('Bill this period')" variant="solid" :loading="busy" data-testid="gd-b-go" @click="billPeriod" />
      </div>
      <div v-if="preview" class="mb-3 max-w-xl rounded border p-3" data-testid="gd-b-result">
        <div class="flex justify-between"><span>{{ preview.shifts }} {{ __('shifts worked') }}</span><b>{{ preview.base }}</b></div>
        <div class="flex justify-between"><span>{{ __('Night and holiday premium') }}</span><b>{{ preview.premium }}</b></div>
        <div class="flex justify-between"><span>{{ __('Overtime') }}</span><b>{{ preview.overtime }}</b></div>
        <div class="flex justify-between text-red-700"><span>{{ __('Shortfall credit') }} ({{ preview.shortfall_shifts }} {{ __('unfilled shifts') }})</span><b>-{{ preview.credit }}</b></div>
        <div class="mt-1 flex justify-between border-t pt-1 text-lg"><span>{{ __('Net to bill') }}</span><b data-testid="gd-b-net">{{ preview.net }}</b></div>
      </div>
      <table v-if="history.length" class="w-full max-w-5xl border-collapse" data-testid="gd-b-history">
        <thead><tr><th v-for="h in ['From', 'To', 'Shifts', 'Premium', 'Overtime', 'Shortfall credit', 'Net to bill']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="h in history" :key="h.name">
            <td :class="td">{{ fmtDate(h.period_start) }}</td><td :class="td">{{ fmtDate(h.period_end) }}</td><td :class="td">{{ h.shifts_billed }}</td>
            <td :class="td">{{ h.premium_amount }}</td><td :class="td">{{ h.overtime_amount }}</td><td :class="td">{{ h.shortfall_credit }}</td><td :class="td">{{ h.net_amount }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- Incidents -->
    <section v-if="tab === 'incidents'" data-testid="gd-incidents">
      <div class="mb-4 flex flex-wrap items-end gap-2 rounded border p-3" data-testid="gd-new-incident">
        <FormControl v-model="ni.post" type="select" :label="__('Post')" :options="postOptions" data-testid="gd-i-post" />
        <FormControl v-model="ni.severity" type="select" :label="__('Severity')" :options="severities" data-testid="gd-i-severity" />
        <FormControl v-model="ni.description" :label="__('What happened')" data-testid="gd-i-text" />
        <input type="file" accept="image/*" :aria-label="__('Photo')" data-testid="gd-i-photo" @change="pickPhoto" />
        <Button :label="__('Report')" variant="solid" :loading="busy" data-testid="gd-i-save" @click="report" />
      </div>
      <p v-if="loaded && !incidents.length" class="text-ink-gray-5" data-testid="gd-i-empty">{{ __('No incidents.') }}</p>
      <div v-for="i in incidents" :key="i.name" class="flex flex-wrap items-center gap-3 border-b py-2" data-testid="gd-incident">
        <span class="min-w-60 flex-1"><b>{{ postName(i.post) }}</b> · {{ fmtDate(i.occurred_at, true) }}<span class="block text-ink-gray-7">{{ i.description }}</span><a v-if="i.photo" :href="i.photo" target="_blank" class="text-sm text-ink-blue-3 hover:underline">{{ __('Photo') }}</a></span>
        <Badge :label="__(i.severity)" :theme="i.severity === 'Low' ? 'gray' : i.severity === 'Medium' ? 'orange' : 'red'" />
        <Badge :label="__(i.status)" :theme="i.status === 'Open' ? 'blue' : 'green'" />
        <Button v-if="!i.client_notified" :label="__('Share with client')" size="sm" data-testid="gd-i-share" @click="run(() => api('guarding.share_incident', { incident: i.name }), __('Shared with the client'))" />
        <span v-else class="text-sm text-ink-gray-5">{{ __('Shared with the client') }}</span>
        <Button v-if="i.status === 'Open'" :label="__('Close')" size="sm" data-testid="gd-i-close" @click="run(() => api('guarding.close_incident', { incident: i.name }))" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { apiWrite } from '../lib/outbox'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const tabs = [
  { id: 'today', label: __('Today') },
  { id: 'roster', label: __('Roster') },
  { id: 'guards', label: __('Guards') },
  { id: 'posts', label: __('Posts') },
  { id: 'billing', label: __('Billing') },
  { id: 'incidents', label: __('Incidents') },
]
const roles = ['Guard', 'Shift leader', 'Supervisor'].map((r) => ({ label: __(r), value: r }))
const severities = ['Low', 'Medium', 'High', 'Critical'].map((r) => ({ label: __(r), value: r }))
const tab = ref('today')
const day = ref('')
const board = ref({ posts: [], overtime: [] })
const expiring = ref([])
const guards = ref([])
const posts = ref([])
const incidents = ref([])
const open = ref('')
const loaded = ref(false)
const busy = ref(false)
const error = ref('')
const message = ref('')
const logs = reactive({})
const cover = reactive({})
const gen = reactive({ post: '', start: '', days: 7, rotate: true })
const ng = reactive({ guard_name: '', role_title: 'Guard', licence_expiry: '', training_expiry: '', medical_expiry: '', rate: '', employee: '' })
const np = reactive({ post_name: '', contract: '', shift_hours: '12', day_headcount: 1, night_headcount: 1, instructions: '', billing_basis: 'Per shift', rate: 0, night_premium_percent: 0, overtime_premium_percent: 0, shortfall_credit_percent: 100 })
const bill = reactive({ post: '', start: '', end: '' })
const preview = ref(null)
const history = ref([])
const ni = reactive({ post: '', severity: 'Low', description: '', photo: '' })
const eq = reactive({ item: '', serial_no: '' })

const guardOptions = computed(() => [{ label: __('Choose a guard'), value: '' }, ...guards.value.filter((g) => g.status === 'Active').map((g) => ({ label: g.guard_name, value: g.name }))])
const postOptions = computed(() => [{ label: __('Choose a post'), value: '' }, ...posts.value.filter((p) => p.status === 'Active').map((p) => ({ label: p.post_name, value: p.name }))])
const guardName = (n) => guards.value.find((g) => g.name === n)?.guard_name || n
const postName = (n) => posts.value.find((p) => p.name === n)?.post_name || n

async function load() {
  ;[board.value, expiring.value, guards.value, posts.value, incidents.value] = await Promise.all([
    api('guarding.board', { day: day.value || undefined }),
    api('guarding.expiring'),
    api('guarding.guards'),
    api('guarding.posts'),
    api('guarding.incidents'),
  ])
  day.value = board.value.day
  gen.start = gen.start || board.value.day
  loaded.value = true
}
async function run(fn, done) {
  busy.value = true
  error.value = ''
  message.value = ''
  try {
    const r = await fn()
    if (r?.queued) message.value = __('Saved on this device. It is sent when you are back online.')
    else if (done) message.value = done
    await load()
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    busy.value = false
  }
}
const checkIn = (s) => run(() => apiWrite('guarding.check_in', { shift: s.name, at_ms: Date.now() }, __('Check in')), __('Checked in'))
const checkOut = (s) => run(() => apiWrite('guarding.check_out', { shift: s.name, log: logs[s.name] || '', at_ms: Date.now() }, __('Check out')), __('Checked out'))
const replace = (s) => run(() => api('guarding.replace_guard', { shift: s.name, new_guard: cover[s.name] }), __('Guard changed'))
const generate = () => run(async () => {
  const r = await api('guarding.generate_roster', { post: gen.post, start: gen.start, days: gen.days, rotate: gen.rotate ? 1 : 0 })
  message.value = `${r.created} ${__('shifts added')}` + (r.unfilled ? `, ${r.unfilled} ${__('still need a guard')}` : '')
})
const addGuard = () => run(async () => {
  await api('guarding.save_guard', { values: { ...ng, rate: ng.rate || 0, employee: ng.employee || null } })
  ng.guard_name = ''
}, __('Guard added'))
const addPost = () => run(async () => {
  await api('guarding.save_post', { values: { ...np, contract: np.contract || null } })
  np.post_name = ''
}, __('Post added'))
const issue = (g) => run(async () => {
  await api('guarding.issue_equipment', { guard: g.name, item: eq.item, serial_no: eq.serial_no })
  eq.item = ''
  eq.serial_no = ''
}, __('Equipment issued'))
const giveBack = (e, condition = 'Good') => run(() => api('guarding.return_equipment', { name: e.name, condition }), __('Equipment returned'))

async function pickPhoto(ev) {
  const file = ev.target.files?.[0]
  if (!file) return
  const form = new FormData()
  form.append('file', file)
  form.append('is_private', '0')
  const res = await fetch('/api/method/upload_file', { method: 'POST', body: form, headers: { 'X-Frappe-CSRF-Token': window.csrf_token || '' }, credentials: 'same-origin' })
  const out = await res.json()
  ni.photo = out.message?.file_url || ''
}
const report = () => run(async () => {
  await api('guarding.report_incident', { post: ni.post, description: ni.description, severity: ni.severity, photo: ni.photo || null })
  ni.description = ''
  ni.photo = ''
}, __('Incident reported'))
async function previewBill() {
  error.value = ''
  try {
    preview.value = await api('guarding.billing_preview', { post: bill.post, start: bill.start, end: bill.end })
    history.value = await api('guarding.billing_history', { post: bill.post })
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
}
const billPeriod = () => run(async () => {
  await api('guarding.bill_period', { post: bill.post, start: bill.start, end: bill.end })
  await previewBill()
}, __('Period billed'))
onMounted(() => run(async () => {
  const d = new Date()
  const iso = (x) => new Date(x.getTime() - x.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
  bill.start = iso(new Date(d.getFullYear(), d.getMonth() - 1, 1))
  bill.end = iso(new Date(d.getFullYear(), d.getMonth(), 0))
}))
</script>
