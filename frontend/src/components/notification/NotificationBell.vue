<template>
  <div class="relative">
    <button @click="showDropdown = !showDropdown" class="relative p-2 rounded-lg hover:bg-gray-100">
      <svg class="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"/>
      </svg>
      <span v-if="store.unreadCount > 0" class="absolute -top-0.5 -right-0.5 w-4 h-4 bg-red-500 rounded-full text-white text-xs flex items-center justify-center">
        {{ store.unreadCount > 9 ? '9+' : store.unreadCount }}
      </span>
    </button>

    <div v-if="showDropdown" class="absolute right-0 mt-2 w-80 bg-white rounded-lg shadow-lg border border-gray-200 z-50 max-h-96 overflow-y-auto">
      <div class="p-3 border-b border-gray-100 flex items-center justify-between">
        <span class="font-medium text-sm">通知</span>
        <button @click="store.markAllRead()" class="text-xs text-blue-600 hover:text-blue-800">全部已读</button>
      </div>
      <div v-if="store.notifications.length === 0" class="p-4 text-center text-sm text-gray-500">暂无通知</div>
      <div v-for="n in store.notifications.slice(0, 8)" :key="n.id"
           @click="store.markRead(n.id)"
           :class="['p-3 border-b border-gray-50 cursor-pointer hover:bg-gray-50', !n.is_read && 'bg-blue-50']">
        <p class="text-sm font-medium text-gray-800">{{ n.title }}</p>
        <p class="text-xs text-gray-500 mt-0.5">{{ n.message }}</p>
      </div>
    </div>

    <div v-if="showDropdown" @click="showDropdown = false" class="fixed inset-0 z-40"></div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useNotificationStore } from '../../stores/notifications'

const store = useNotificationStore()
const showDropdown = ref(false)

onMounted(() => {
  store.fetchNotifications()
  store.fetchUnreadCount()
  setInterval(() => store.fetchUnreadCount(), 30000)
})
</script>
