<template>
  <div class="space-y-6">
    <h2 class="text-xl font-bold text-gray-800">仪表盘</h2>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <div class="bg-white p-5 rounded-xl shadow-sm border border-gray-100">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
            <svg class="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>
          </div>
          <div>
            <p class="text-2xl font-bold text-gray-800">{{ todayEvents.length }}</p>
            <p class="text-sm text-gray-500">今日日程</p>
          </div>
        </div>
      </div>

      <div class="bg-white p-5 rounded-xl shadow-sm border border-gray-100">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 bg-amber-100 rounded-lg flex items-center justify-center">
            <svg class="w-5 h-5 text-amber-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
          </div>
          <div>
            <p class="text-2xl font-bold text-gray-800">{{ pendingMeetings.length }}</p>
            <p class="text-sm text-gray-500">待处理会议</p>
          </div>
        </div>
      </div>

      <div class="bg-white p-5 rounded-xl shadow-sm border border-gray-100">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
            <svg class="w-5 h-5 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"/></svg>
          </div>
          <div>
            <p class="text-2xl font-bold text-gray-800">{{ notifStore.unreadCount }}</p>
            <p class="text-sm text-gray-500">未读通知</p>
          </div>
        </div>
      </div>
    </div>

    <!-- Upcoming Events -->
    <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
      <h3 class="font-semibold text-gray-800 mb-3">近期日程</h3>
      <div v-if="upcomingEvents.length === 0" class="text-sm text-gray-500">暂无近期日程</div>
      <div v-for="event in upcomingEvents" :key="event.id" class="flex items-center gap-3 py-2 border-b border-gray-50 last:border-0">
        <div class="w-2 h-2 rounded-full" :style="{ backgroundColor: event.color || '#3788d8' }"></div>
        <div class="flex-1">
          <p class="text-sm font-medium text-gray-800">{{ event.title }}</p>
          <p class="text-xs text-gray-500">{{ formatTime(event.start_time) }} - {{ formatTime(event.end_time) }}</p>
        </div>
      </div>
    </div>

    <!-- Pending Meeting Invites -->
    <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
      <h3 class="font-semibold text-gray-800 mb-3">待处理会议邀请</h3>
      <div v-if="pendingMeetings.length === 0" class="text-sm text-gray-500">暂无待处理邀请</div>
      <div v-for="m in pendingMeetings" :key="m.id" class="flex items-center justify-between py-2 border-b border-gray-50 last:border-0">
        <div>
          <p class="text-sm font-medium text-gray-800">{{ m.title }}</p>
          <p class="text-xs text-gray-500">{{ m.duration_minutes }}分钟 · 状态: {{ statusLabel(m.status) }}</p>
        </div>
        <router-link to="/meetings" class="text-xs text-blue-600 hover:text-blue-800">查看</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useCalendarStore } from '../stores/calendar'
import { useMeetingStore } from '../stores/meetings'
import { useNotificationStore } from '../stores/notifications'
import dayjs from 'dayjs'

const calendarStore = useCalendarStore()
const meetingStore = useMeetingStore()
const notifStore = useNotificationStore()

const today = dayjs().format('YYYY-MM-DD')
const weekEnd = dayjs().add(7, 'day').format('YYYY-MM-DD')

const todayEvents = computed(() =>
  calendarStore.events.filter((e) => e.start_time?.startsWith(today))
)

const upcomingEvents = computed(() =>
  calendarStore.events.slice(0, 10)
)

const pendingMeetings = computed(() =>
  meetingStore.meetings.filter((m) => m.status === 'pending' || m.status === 'conflict_detected')
)

function formatTime(isoStr) {
  if (!isoStr) return ''
  return dayjs(isoStr).format('MM/DD HH:mm')
}

function statusLabel(status) {
  const map = { pending: '待确认', confirmed: '已确认', cancelled: '已取消', conflict_detected: '冲突待解决' }
  return map[status] || status
}

onMounted(async () => {
  await Promise.all([
    calendarStore.fetchEvents(today + 'T00:00:00', weekEnd + 'T23:59:59'),
    meetingStore.fetchMeetings(),
    notifStore.fetchUnreadCount(),
  ])
})
</script>
