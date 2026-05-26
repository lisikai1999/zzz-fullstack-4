<template>
  <div class="space-y-4">
    <div class="flex items-center justify-between">
      <h2 class="text-xl font-bold text-gray-800">日历</h2>
      <button @click="showModal = true" class="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition">
        新建日程
      </button>
    </div>

    <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-4">
      <FullCalendar :options="calendarOptions" ref="calendarRef" />
    </div>

    <!-- Event Modal -->
    <div v-if="showModal" class="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div class="fixed inset-0 bg-black/40" @click="closeModal"></div>
      <div class="relative bg-white rounded-xl shadow-xl w-full max-w-md p-6 max-h-[90vh] overflow-y-auto">
        <h3 class="text-lg font-semibold mb-4">{{ editingEvent ? '编辑日程' : '新建日程' }}</h3>
        <form @submit.prevent="saveEvent" class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">标题</label>
            <input v-model="form.title" required class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">日历</label>
            <select v-model="form.calendar_id" class="w-full px-3 py-2 border border-gray-300 rounded-lg">
              <option v-for="cal in calendars" :key="cal.id" :value="cal.id">{{ cal.name }}</option>
            </select>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">开始时间</label>
              <input v-model="form.start_time" type="datetime-local" required class="w-full px-3 py-2 border border-gray-300 rounded-lg" />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">结束时间</label>
              <input v-model="form.end_time" type="datetime-local" required class="w-full px-3 py-2 border border-gray-300 rounded-lg" />
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">地点</label>
            <input v-model="form.location" class="w-full px-3 py-2 border border-gray-300 rounded-lg" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">描述</label>
            <textarea v-model="form.description" rows="2" class="w-full px-3 py-2 border border-gray-300 rounded-lg"></textarea>
          </div>
          <div class="flex items-center gap-2">
            <input v-model="form.all_day" type="checkbox" id="allday" class="rounded" />
            <label for="allday" class="text-sm text-gray-700">全天事件</label>
          </div>
          <div class="flex gap-2 pt-2">
            <button type="submit" class="flex-1 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition">保存</button>
            <button type="button" @click="closeModal" class="flex-1 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition">取消</button>
            <button v-if="editingEvent" type="button" @click="deleteEvent" class="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition">删除</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import FullCalendar from '@fullcalendar/vue3'
import dayGridPlugin from '@fullcalendar/daygrid'
import timeGridPlugin from '@fullcalendar/timegrid'
import interactionPlugin from '@fullcalendar/interaction'
import listPlugin from '@fullcalendar/list'
import { useCalendarStore } from '../stores/calendar'
import { storeToRefs } from 'pinia'
import dayjs from 'dayjs'

const calendarStore = useCalendarStore()
const { calendars, events } = storeToRefs(calendarStore)

const showModal = ref(false)
const editingEvent = ref(null)
const calendarRef = ref(null)

const form = ref({
  title: '',
  calendar_id: '',
  start_time: '',
  end_time: '',
  location: '',
  description: '',
  all_day: false,
})

const isMobile = ref(window.innerWidth < 768)

const calendarOptions = computed(() => ({
  plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin, listPlugin],
  initialView: isMobile.value ? 'listWeek' : 'timeGridWeek',
  headerToolbar: isMobile.value
    ? { left: 'prev,next', center: 'title', right: 'today' }
    : { left: 'prev,next today', center: 'title', right: 'dayGridMonth,timeGridWeek,timeGridDay,listWeek' },
  footerToolbar: isMobile.value
    ? { center: 'dayGridMonth,timeGridWeek,listWeek' }
    : false,
  locale: 'zh-cn',
  editable: true,
  selectable: true,
  selectMirror: true,
  dayMaxEvents: true,
  nowIndicator: true,
  slotMinTime: '07:00:00',
  slotMaxTime: '20:00:00',
  height: 'auto',
  events: events.value.map((e) => ({
    id: e.id,
    title: e.title,
    start: e.start_time,
    end: e.end_time,
    allDay: e.all_day,
    backgroundColor: e.color || '#3788d8',
    borderColor: e.color || '#3788d8',
    extendedProps: { calendar_id: e.calendar_id, description: e.description, location: e.location },
  })),
  select: handleSelect,
  eventClick: handleEventClick,
  eventDrop: handleEventDrop,
  eventResize: handleEventResize,
  datesSet: handleDatesSet,
}))

function handleSelect(info) {
  form.value = {
    title: '',
    calendar_id: calendars.value[0]?.id || '',
    start_time: dayjs(info.start).format('YYYY-MM-DDTHH:mm'),
    end_time: dayjs(info.end).format('YYYY-MM-DDTHH:mm'),
    location: '',
    description: '',
    all_day: info.allDay,
  }
  editingEvent.value = null
  showModal.value = true
}

function handleEventClick(info) {
  const event = events.value.find((e) => e.id === info.event.id)
  if (!event) return
  form.value = {
    title: event.title,
    calendar_id: event.calendar_id,
    start_time: dayjs(event.start_time).format('YYYY-MM-DDTHH:mm'),
    end_time: dayjs(event.end_time).format('YYYY-MM-DDTHH:mm'),
    location: event.location || '',
    description: event.description || '',
    all_day: event.all_day,
  }
  editingEvent.value = event
  showModal.value = true
}

async function handleEventDrop(info) {
  await calendarStore.updateEvent(info.event.id, {
    start_time: info.event.start.toISOString(),
    end_time: info.event.end?.toISOString() || info.event.start.toISOString(),
  })
}

async function handleEventResize(info) {
  await calendarStore.updateEvent(info.event.id, {
    start_time: info.event.start.toISOString(),
    end_time: info.event.end.toISOString(),
  })
}

async function handleDatesSet(info) {
  await calendarStore.fetchEvents(info.startStr, info.endStr)
}

async function saveEvent() {
  const data = {
    ...form.value,
    start_time: new Date(form.value.start_time).toISOString(),
    end_time: new Date(form.value.end_time).toISOString(),
  }
  if (editingEvent.value) {
    await calendarStore.updateEvent(editingEvent.value.id, data)
  } else {
    await calendarStore.createEvent(data)
  }
  closeModal()
  const api = calendarRef.value?.getApi()
  if (api) {
    const view = api.view
    await calendarStore.fetchEvents(view.activeStart.toISOString(), view.activeEnd.toISOString())
  }
}

async function deleteEvent() {
  if (editingEvent.value) {
    await calendarStore.deleteEvent(editingEvent.value.id)
    closeModal()
  }
}

function closeModal() {
  showModal.value = false
  editingEvent.value = null
}

function handleResize() {
  isMobile.value = window.innerWidth < 768
}

onMounted(() => {
  calendarStore.fetchCalendars()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
})
</script>
