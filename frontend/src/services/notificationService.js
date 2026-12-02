import api from './api';

export const notificationService = {
  async listNotifications(params = {}) {
    const { data } = await api.get('/api/notifications', { params });
    return data;
  },

  async markRead(id) {
    const { data } = await api.put(`/api/notifications/${id}/read`);
    return data;
  },

  async sendTest(payload = {}) {
    const { data } = await api.post('/api/notifications/test', payload);
    return data;
  },
};
