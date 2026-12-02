import api from './api';

export const reminderService = {
  async listReminders(params = {}) {
    const { data } = await api.get('/api/reminders', { params });
    return data;
  },

  async getTodayReminders(params = {}) {
    const { data } = await api.get('/api/reminders/today', { params });
    return data;
  },

  async getUpcomingReminders(params = {}) {
    const { data } = await api.get('/api/reminders/upcoming', { params });
    return data;
  },

  async createReminder(payload) {
    const { data } = await api.post('/api/reminders', payload);
    return data;
  },

  async updateReminder(id, payload) {
    const { data } = await api.put(`/api/reminders/${id}`, payload);
    return data;
  },

  async markTaken(id, notes = '') {
    const { data } = await api.post(`/api/reminders/${id}/taken`, { notes });
    return data;
  },

  async snooze(id, snoozeMinutes = 15, notes = '') {
    const { data } = await api.post(`/api/reminders/${id}/snooze`, {
      snooze_minutes: snoozeMinutes,
      notes,
    });
    return data;
  },

  async skip(id, notes = '') {
    const { data } = await api.post(`/api/reminders/${id}/skip`, { notes });
    return data;
  },

  async getHistory(params = {}) {
    const { data } = await api.get('/api/history', { params });
    return data;
  },
};
