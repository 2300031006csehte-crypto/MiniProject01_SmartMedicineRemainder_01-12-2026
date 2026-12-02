import api from './api';

export const analyticsService = {
  async getAdherenceSummary(params = {}) {
    const { data } = await api.get('/api/analytics/adherence', { params });
    return data;
  },

  async getDaily(params = {}) {
    const { data } = await api.get('/api/analytics/daily', { params });
    return data;
  },

  async getWeekly(params = {}) {
    const { data } = await api.get('/api/analytics/weekly', { params });
    return data;
  },

  async getMonthly(params = {}) {
    const { data } = await api.get('/api/analytics/monthly', { params });
    return data;
  },
};
