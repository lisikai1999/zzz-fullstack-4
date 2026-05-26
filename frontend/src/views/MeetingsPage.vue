<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h2 class="text-xl font-bold text-gray-800">会议管理</h2>
      <button @click="showCreate = true" class="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition">
        发起会议
      </button>
    </div>

    <!-- Meeting List -->
    <div class="space-y-4">
      <div v-for="meeting in meetings" :key="meeting.id"
           class="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
        <div class="flex items-start justify-between">
          <div>
            <h3 class="font-semibold text-gray-800">{{ meeting.title }}</h3>
            <p class="text-sm text-gray-500 mt-1">{{ meeting.description }}</p>
            <div class="flex items-center gap-4 mt-2 text-xs text-gray-500">
              <span>{{ meeting.duration_minutes }}分钟</span>
              <span v-if="meeting.location">{{ meeting.location }}</span>
              <span :class="statusClass(meeting.status)">{{ statusLabel(meeting.status) }}</span>
            </div>
          </div>
          <div class="flex gap-2">
            <button v-if="meeting.status === 'pending' || meeting.status === 'conflict_detected'"
                    @click="resolveConflicts(meeting.id)"
                    class="px-3 py-1.5 text-xs bg-amber-100 text-amber-700 rounded-lg hover:bg-amber-200 transition">
              冲突调解
            </button>
          </div>
        </div>

        <!-- Participants -->
        <div class="mt-3 flex flex-wrap gap-2">
          <span v-for="p in meeting.participants" :key="p.user_id"
                :class="['px-2 py-1 rounded-full text-xs', participantClass(p.response)]">
            {{ p.display_name }} · {{ responseLabel(p.response) }}
          </span>
        </div>

        <!-- Proposed Slots -->
        <div class="mt-3 space-y-1">
          <div v-for="slot in meeting.proposed_slots" :key="slot.id"
               class="flex items-center justify-between text-sm p-2 rounded-lg bg-gray-50">
            <span>{{ formatSlot(slot.start_time) }} - {{ formatSlot(slot.end_time) }}</span>
            <div class="flex items-center gap-2">
              <span v-if="slot.score" class="text-xs text-blue-600 font-medium">得分: {{ (slot.score * 100).toFixed(0) }}</span>
              <span v-if="slot.is_auto_suggested" class="text-xs bg-green-100 text-green-700 px-1.5 py-0.5 rounded">AI推荐</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Conflict Resolution Results -->
    <div v-if="conflictResult" class="bg-white rounded-xl shadow-sm border border-amber-200 p-5">
      <h3 class="font-semibold text-amber-800 mb-2">冲突调解结果</h3>
      <p class="text-sm text-gray-600 mb-3">{{ conflictResult.conflict_summary }}</p>
      <p class="text-xs text-gray-500 mb-3">算法: {{ conflictResult.algorithm_used }}</p>

      <div class="space-y-3">
        <div v-for="(suggestion, idx) in conflictResult.suggestions" :key="idx"
             class="p-3 border border-gray-200 rounded-lg">
          <div class="flex items-center justify-between mb-2">
            <span class="text-sm font-medium">方案 {{ idx + 1 }}</span>
            <span class="text-sm font-bold text-blue-600">{{ (suggestion.score * 100).toFixed(1) }}分</span>
          </div>
          <p class="text-sm text-gray-700">{{ formatSlot(suggestion.start_time) }} - {{ formatSlot(suggestion.end_time) }}</p>
          <p class="text-xs text-gray-500 mt-1">{{ suggestion.reason }}</p>

          <div v-if="suggestion.participants_available.length" class="mt-2">
            <span class="text-xs text-green-600">可参加: {{ suggestion.participants_available.length }}人</span>
          </div>
          <div v-if="suggestion.participants_needing_changes.length" class="mt-1">
            <div v-for="change in suggestion.participants_needing_changes" :key="change.user_id" class="text-xs text-amber-600">
              {{ change.display_name }}: 需调整 "{{ change.conflicting_event }}" ({{ change.suggested_action }})
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Create Meeting Modal -->
    <div v-if="showCreate" class="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div class="fixed inset-0 bg-black/40" @click="showCreate = false"></div>
      <div class="relative bg-white rounded-xl shadow-xl w-full max-w-lg p-6 max-h-[90vh] overflow-y-auto">
        <h3 class="text-lg font-semibold mb-4">发起新会议</h3>
        <form @submit.prevent="createMeeting" class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">会议标题</label>
            <input v-model="newMeeting.title" required class="w-full px-3 py-2 border border-gray-300 rounded-lg" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">描述</label>
            <textarea v-model="newMeeting.description" rows="2" class="w-full px-3 py-2 border border-gray-300 rounded-lg"></textarea>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">时长(分钟)</label>
              <input v-model.number="newMeeting.duration_minutes" type="number" min="15" step="15" class="w-full px-3 py-2 border border-gray-300 rounded-lg" />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">地点</label>
              <input v-model="newMeeting.location" class="w-full px-3 py-2 border border-gray-300 rounded-lg" />
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">参与者(用户ID, 逗号分隔)</label>
            <input v-model="participantInput" class="w-full px-3 py-2 border border-gray-300 rounded-lg" placeholder="搜索并添加参与者" />
            <div v-if="searchResults.length" class="mt-1 border border-gray-200 rounded-lg max-h-32 overflow-y-auto">
              <div v-for="u in searchResults" :key="u.id" @click="addParticipant(u)"
                   class="px-3 py-2 hover:bg-gray-50 cursor-pointer text-sm">
                {{ u.display_name }} ({{ u.username }})
              </div>
            </div>
            <div class="flex flex-wrap gap-1 mt-2">
              <span v-for="p in selectedParticipants" :key="p.id"
                    class="px-2 py-1 bg-blue-100 text-blue-700 text-xs rounded-full flex items-center gap-1">
                {{ p.display_name }}
                <button type="button" @click="removeParticipant(p.id)" class="text-blue-500 hover:text-red-500">&times;</button>
              </span>
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">建议时间段</label>
            <div v-for="(slot, idx) in newMeeting.slots" :key="idx" class="flex gap-2 mb-2">
              <input v-model="slot.start" type="datetime-local" class="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <input v-model="slot.end" type="datetime-local" class="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <button type="button" @click="newMeeting.slots.splice(idx, 1)" class="text-red-500 text-sm">&times;</button>
            </div>
            <button type="button" @click="addSlot" class="text-sm text-blue-600 hover:text-blue-800">+ 添加时间段</button>
          </div>
          <div class="flex gap-2">
            <button type="submit" class="flex-1 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition">创建</button>
            <button type="button" @click="showCreate = false" class="flex-1 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition">取消</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useMeetingStore } from '../stores/meetings'
import { storeToRefs } from 'pinia'
import api from '../api'
import dayjs from 'dayjs'

const meetingStore = useMeetingStore()
const { meetings, conflictResolution: conflictResult } = storeToRefs(meetingStore)

const showCreate = ref(false)
const participantInput = ref('')
const searchResults = ref([])
const selectedParticipants = ref([])

const newMeeting = ref({
  title: '',
  description: '',
  duration_minutes: 60,
  location: '',
  slots: [{ start: '', end: '' }],
})

watch(participantInput, async (val) => {
  if (val.length >= 2) {
    const { data } = await api.get('/auth/users/search', { params: { q: val } })
    searchResults.value = data
  } else {
    searchResults.value = []
  }
})

function addParticipant(user) {
  if (!selectedParticipants.value.find((p) => p.id === user.id)) {
    selectedParticipants.value.push(user)
  }
  participantInput.value = ''
  searchResults.value = []
}

function removeParticipant(id) {
  selectedParticipants.value = selectedParticipants.value.filter((p) => p.id !== id)
}

function addSlot() {
  newMeeting.value.slots.push({ start: '', end: '' })
}

async function createMeeting() {
  const data = {
    title: newMeeting.value.title,
    description: newMeeting.value.description,
    duration_minutes: newMeeting.value.duration_minutes,
    location: newMeeting.value.location,
    participant_ids: selectedParticipants.value.map((p) => p.id),
    proposed_slots: newMeeting.value.slots
      .filter((s) => s.start && s.end)
      .map((s) => ({
        start_time: new Date(s.start).toISOString(),
        end_time: new Date(s.end).toISOString(),
      })),
  }
  await meetingStore.createMeeting(data)
  showCreate.value = false
  newMeeting.value = { title: '', description: '', duration_minutes: 60, location: '', slots: [{ start: '', end: '' }] }
  selectedParticipants.value = []
  await meetingStore.fetchMeetings()
}

async function resolveConflicts(meetingId) {
  await meetingStore.resolveConflicts(meetingId)
  await meetingStore.fetchMeetings()
}

function formatSlot(iso) {
  return iso ? dayjs(iso).format('MM/DD HH:mm') : ''
}

function statusLabel(s) {
  return { pending: '待确认', confirmed: '已确认', cancelled: '已取消', conflict_detected: '冲突待解决' }[s] || s
}

function statusClass(s) {
  return {
    pending: 'text-amber-600 bg-amber-50 px-2 py-0.5 rounded',
    confirmed: 'text-green-600 bg-green-50 px-2 py-0.5 rounded',
    cancelled: 'text-gray-500 bg-gray-100 px-2 py-0.5 rounded',
    conflict_detected: 'text-red-600 bg-red-50 px-2 py-0.5 rounded',
  }[s] || ''
}

function participantClass(r) {
  return {
    accepted: 'bg-green-100 text-green-700',
    declined: 'bg-red-100 text-red-700',
    tentative: 'bg-amber-100 text-amber-700',
    pending: 'bg-gray-100 text-gray-600',
  }[r] || 'bg-gray-100 text-gray-600'
}

function responseLabel(r) {
  return { accepted: '已接受', declined: '已拒绝', tentative: '待定', pending: '未回复' }[r] || r
}

onMounted(() => {
  meetingStore.fetchMeetings()
})
</script>
