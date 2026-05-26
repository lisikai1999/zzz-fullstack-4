import { defineStore } from 'pinia'
import api from '../api'

export const useTeamStore = defineStore('teams', {
  state: () => ({
    teams: [],
    currentTeam: null,
  }),
  actions: {
    async fetchTeams() {
      const { data } = await api.get('/teams')
      this.teams = data
    },
    async getTeam(id) {
      const { data } = await api.get(`/teams/${id}`)
      this.currentTeam = data
      return data
    },
    async createTeam(team) {
      const { data } = await api.post('/teams', team)
      this.teams.push(data)
      return data
    },
    async addMember(teamId, userId, role = 'member') {
      await api.post(`/teams/${teamId}/members`, { user_id: userId, role })
    },
    async removeMember(teamId, userId) {
      await api.delete(`/teams/${teamId}/members/${userId}`)
    },
  },
})
