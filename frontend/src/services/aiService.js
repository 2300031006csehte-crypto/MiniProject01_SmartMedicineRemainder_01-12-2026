import api from './api';

export const aiService = {
  async chat(payload) {
    const { data } = await api.post('/api/ai/chat', payload, { timeout: 90000 });
    return data;
  },

  async getInsights(params = {}) {
    const { data } = await api.get('/api/ai/insights', { params });
    return data;
  },

  async analyzeAdherence(payload = {}) {
    const { data } = await api.post('/api/ai/analyze-adherence', payload, { timeout: 90000 });
    return data;
  },
};
