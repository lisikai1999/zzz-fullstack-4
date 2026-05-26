<template>
  <header class="bg-white border-b border-gray-200 px-4 py-3 flex items-center justify-between sticky top-0 z-40">
    <div class="flex items-center gap-3">
      <button @click="$emit('toggle-sidebar')" class="md:hidden p-2 rounded-lg hover:bg-gray-100">
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16"/>
        </svg>
      </button>
      <h1 class="text-lg font-bold text-gray-800">团队日程管理</h1>
    </div>
    <div class="flex items-center gap-3">
      <NotificationBell />
      <div class="flex items-center gap-2">
        <div class="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center text-white text-sm font-medium">
          {{ userInitial }}
        </div>
        <span class="hidden md:inline text-sm text-gray-700">{{ auth.user?.display_name }}</span>
        <button @click="logout" class="text-sm text-gray-500 hover:text-red-500 ml-2">退出</button>
      </div>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import NotificationBell from '../notification/NotificationBell.vue'

defineEmits(['toggle-sidebar'])

const auth = useAuthStore()
const router = useRouter()

const userInitial = computed(() => (auth.user?.display_name || 'U')[0].toUpperCase())

function logout() {
  auth.logout()
  router.push('/login')
}
</script>
