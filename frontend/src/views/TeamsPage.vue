<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h2 class="text-xl font-bold text-gray-800">团队管理</h2>
      <button @click="showCreate = true" class="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition">
        创建团队
      </button>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <div v-for="team in teams" :key="team.id" class="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
        <div class="flex items-center justify-between mb-3">
          <h3 class="font-semibold text-gray-800">{{ team.name }}</h3>
          <span class="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded">{{ team.my_role }}</span>
        </div>
        <p class="text-sm text-gray-500 mb-3">{{ team.description || '暂无描述' }}</p>
        <div class="flex items-center gap-2 text-sm text-gray-500">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z"/>
          </svg>
          {{ team.member_count }} 成员
        </div>
        <button @click="viewTeam(team.id)" class="mt-3 text-sm text-blue-600 hover:text-blue-800">查看详情</button>
      </div>
    </div>

    <!-- Team Detail -->
    <div v-if="currentTeam" class="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
      <h3 class="font-semibold text-gray-800 mb-3">{{ currentTeam.name }} - 成员列表</h3>
      <div class="space-y-2">
        <div v-for="member in currentTeam.members" :key="member.id" class="flex items-center justify-between py-2 border-b border-gray-50">
          <div class="flex items-center gap-3">
            <div class="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center text-white text-sm">
              {{ member.display_name[0] }}
            </div>
            <span class="text-sm text-gray-800">{{ member.display_name }}</span>
          </div>
          <span class="text-xs text-gray-500">{{ member.role }}</span>
        </div>
      </div>
    </div>

    <!-- Create Team Modal -->
    <div v-if="showCreate" class="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div class="fixed inset-0 bg-black/40" @click="showCreate = false"></div>
      <div class="relative bg-white rounded-xl shadow-xl w-full max-w-md p-6">
        <h3 class="text-lg font-semibold mb-4">创建团队</h3>
        <form @submit.prevent="createTeam" class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">团队名称</label>
            <input v-model="newTeam.name" required class="w-full px-3 py-2 border border-gray-300 rounded-lg" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">描述</label>
            <textarea v-model="newTeam.description" rows="2" class="w-full px-3 py-2 border border-gray-300 rounded-lg"></textarea>
          </div>
          <div class="flex gap-2">
            <button type="submit" class="flex-1 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">创建</button>
            <button type="button" @click="showCreate = false" class="flex-1 py-2 border border-gray-300 rounded-lg hover:bg-gray-50">取消</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useTeamStore } from '../stores/teams'
import { storeToRefs } from 'pinia'

const teamStore = useTeamStore()
const { teams, currentTeam } = storeToRefs(teamStore)

const showCreate = ref(false)
const newTeam = ref({ name: '', description: '' })

async function createTeam() {
  await teamStore.createTeam(newTeam.value)
  showCreate.value = false
  newTeam.value = { name: '', description: '' }
  await teamStore.fetchTeams()
}

async function viewTeam(id) {
  await teamStore.getTeam(id)
}

onMounted(() => {
  teamStore.fetchTeams()
})
</script>
