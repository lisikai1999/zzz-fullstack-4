import { defineStore } from 'pinia'
import api from '../api'

export const useCalendarStore = defineStore('calendar', {
  state: () => ({
    calendars: [],
    events: [],
    loading: false,
  }),
  actions: {
    async fetchCalendars() {
      const { data } = await api.get('/calendars')
      this.calendars = data
    },
    async fetchEvents(start, end, calendarId = null) {
      this.loading = true
      const params = {}
      if (start) params.start = start
      if (end) params.end = end
      if (calendarId) params.calendar_id = calendarId
      const { data } = await api.get('/events', { params })
      this.events = data
      this.loading = false
    },
    async createEvent(event) {
      const { data } = await api.post('/events', event)
      this.events.push(data)
      return data
    },
    async updateEvent(id, updates) {
      const { data } = await api.put(`/events/${id}`, updates)
      const idx = this.events.findIndex((e) => e.id === id)
      if (idx !== -1) this.events[idx] = data
      return data
    },
    async deleteEvent(id) {
      await api.delete(`/events/${id}`)
      this.events = this.events.filter((e) => e.id !== id)
    },
    async createCalendar(cal) {
      const { data } = await api.post('/calendars', cal)
      this.calendars.push(data)
      return data
    },
    async exportIcs(calendarId) {
      const response = await api.get(`/ics/export/${calendarId}`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.download = 'calendar.ics'
      link.click()
      window.URL.revokeObjectURL(url)
    },
    async importIcs(calendarId, file) {
      const formData = new FormData()
      formData.append('file', file)
      const { data } = await api.post(`/ics/import/${calendarId}`, formData)
      return data
    },
  },
})
