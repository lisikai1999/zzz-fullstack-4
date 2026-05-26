<template>
  <div class="space-y-6 max-w-2xl">
    <h2 class="text-xl font-bold text-gray-800">设置</h2>

    <!-- Profile -->
    <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
      <h3 class="font-semibold text-gray-800 mb-4">个人信息</h3>
      <div class="space-y-3">
        <div class="flex items-center gap-3">
          <span class="text-sm text-gray-500 w-20">用户名:</span>
          <span class="text-sm text-gray-800">{{ auth.user?.username }}</span>
        </div>
        <div class="flex items-center gap-3">
          <span class="text-sm text-gray-500 w-20">邮箱:</span>
          <span class="text-sm text-gray-800">{{ auth.user?.email }}</span>
        </div>
        <div class="flex items-center gap-3">
          <span class="text-sm text-gray-500 w-20">时区:</span>
          <span class="text-sm text-gray-800">{{ auth.user?.timezone }}</span>
        </div>
        <div class="flex items-center gap-3">
          <span class="text-sm text-gray-500 w-20">工作时间:</span>
          <span class="text-sm text-gray-800">{{ auth.user?.preferred_hours_start }} - {{ auth.user?.preferred_hours_end }}</span>
        </div>
      </div>
    </div>

    <!-- Calendar Export/Import -->
    <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
      <h3 class="font-semibold text-gray-800 mb-4">日历导入/导出 (ICS)</h3>
      <div class="space-y-3">
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">选择日历</label>
          <select v-model="selectedCalendar" class="w-full px-3 py-2 border border-gray-300 rounded-lg">
            <option v-for="cal in calendars" :key="cal.id" :value="cal.id">{{ cal.name }}</option>
          </select>
        </div>
        <div class="flex gap-3">
          <button @click="exportCalendar" :disabled="!selectedCalendar"
                  class="px-4 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 disabled:opacity-50 transition">
            导出 ICS
          </button>
          <label class="px-4 py-2 bg-indigo-600 text-white text-sm rounded-lg hover:bg-indigo-700 cursor-pointer transition">
            导入 ICS
            <input type="file" accept=".ics" @change="importCalendar" class="hidden" />
          </label>
        </div>
        <p v-if="importResult" class="text-sm text-green-600">{{ importResult }}</p>
      </div>
    </div>

    <!-- OAuth -->
    <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
      <h3 class="font-semibold text-gray-800 mb-4">第三方登录</h3>
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-3">
          <svg class="w-6 h-6" viewBox="0 0 24 24" fill="currentColor"><path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/></svg>
          <span class="text-sm text-gray-800">GitHub</span>
        </div>
        <button @click="linkGithub" class="px-3 py-1.5 text-sm border border-gray-300 rounded-lg hover:bg-gray-50">绑定</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useCalendarStore } from '../stores/calendar'
import { storeToRefs } from 'pinia'

const auth = useAuthStore()
const calendarStore = useCalendarStore()
const { calendars } = storeToRefs(calendarStore)

const selectedCalendar = ref('')
const importResult = ref('')

async function exportCalendar() {
  await calendarStore.exportIcs(selectedCalendar.value)
}

async function importCalendar(event) {
  const file = event.target.files[0]
  if (!file || !selectedCalendar.value) return
  const result = await calendarStore.importIcs(selectedCalendar.value, file)
  importResult.value = `成功导入 ${result.imported} 个事件`
}

function linkGithub() {
  window.location.href = '/api/auth/github'
}

onMounted(() => {
  calendarStore.fetchCalendars()
  if (calendars.value.length > 0) {
    selectedCalendar.value = calendars.value[0].id
  }
})
</script>
