<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h2 class="text-xl font-bold text-gray-800">通知</h2>
      <button @click="store.markAllRead()" class="text-sm text-blue-600 hover:text-blue-800">全部标为已读</button>
    </div>

    <div class="space-y-2">
      <div v-for="n in store.notifications" :key="n.id"
           @click="store.markRead(n.id)"
           :class="['bg-white rounded-xl shadow-sm border p-4 cursor-pointer transition',
                     n.is_read ? 'border-gray-100' : 'border-blue-200 bg-blue-50/50']">
        <div class="flex items-start gap-3">
          <div :class="['w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0', typeIcon(n.type).bg]">
            <span v-html="typeIcon(n.type).icon" class="w-4 h-4"></span>
          </div>
          <div class="flex-1 min-w-0">
            <p class="text-sm font-medium text-gray-800">{{ n.title }}</p>
            <p class="text-xs text-gray-500 mt-0.5">{{ n.message }}</p>
            <p class="text-xs text-gray-400 mt-1">{{ formatTime(n.created_at) }}</p>
          </div>
          <span v-if="!n.is_read" class="w-2 h-2 bg-blue-500 rounded-full flex-shrink-0 mt-2"></span>
        </div>
      </div>
    </div>

    <div v-if="store.notifications.length === 0" class="text-center py-12 text-gray-500">
      <p>暂无通知</p>
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useNotificationStore } from '../stores/notifications'
import dayjs from 'dayjs'

const store = useNotificationStore()

function formatTime(iso) {
  return iso ? dayjs(iso).format('MM/DD HH:mm') : ''
}

function typeIcon(type) {
  const icons = {
    meeting_invite: { bg: 'bg-blue-100', icon: '<svg class="text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z"/></svg>' },
    meeting_update: { bg: 'bg-green-100', icon: '<svg class="text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>' },
    reminder: { bg: 'bg-amber-100', icon: '<svg class="text-amber-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>' },
    conflict_resolved: { bg: 'bg-red-100', icon: '<svg class="text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"/></svg>' },
    calendar_shared: { bg: 'bg-purple-100', icon: '<svg class="text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z"/></svg>' },
  }
  return icons[type] || icons.reminder
}

onMounted(() => {
  store.fetchNotifications()
})
</script>
