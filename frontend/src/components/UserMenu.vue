<template>
    <Dropdown :options="options" placement="top-start" class="w-full" data-testid="user-menu">
      <template #default="{ open }">
        <button
          type="button"
          class="flex w-full items-center gap-2 rounded p-1.5 text-start text-base text-ink-gray-8 hover:bg-surface-gray-2"
          :class="open && 'bg-surface-gray-2'"
          :aria-label="__('User menu')"
          data-testid="user-menu-button"
        >
          <Avatar :label="name" size="md" />
          <span class="min-w-0 flex-1 truncate">{{ name }}</span>
          <LucideChevronsUpDown class="h-4 w-4 text-ink-gray-5" />
        </button>
      </template>
    </Dropdown>
</template>

<script setup>
import { Avatar, Dropdown } from 'frappe-ui'
import LucideChevronsUpDown from '~icons/lucide/chevrons-up-down'

defineProps({ options: Array, name: String })
</script>
