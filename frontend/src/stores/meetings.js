import { defineStore } from 'pinia'
import api from '../api'

export const useMeetingStore = defineStore('meetings', {
  state: () => ({
    meetings: [],
    currentMeeting: null,
    conflictResolution: null,
  }),
  actions: {
    async fetchMeetings() {
      const { data } = await api.get('/meetings')
      this.meetings = data
    },
    async getMeeting(id) {
      const { data } = await api.get(`/meetings/${id}`)
      this.currentMeeting = data
      return data
    },
    async createMeeting(meeting) {
      const { data } = await api.post('/meetings', meeting)
      this.meetings.push(data)
      return data
    },
    async respond(meetingId, response) {
      await api.post(`/meetings/${meetingId}/respond`, { response })
    },
    async confirmSlot(meetingId, slotId) {
      await api.post(`/meetings/${meetingId}/confirm?slot_id=${slotId}`)
    },
    async resolveConflicts(meetingId) {
      const { data } = await api.get(`/meetings/${meetingId}/resolve-conflicts`)
      this.conflictResolution = data
      return data
    },
  },
})
