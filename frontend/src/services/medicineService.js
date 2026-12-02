import api from './api';

export const medicineService = {
  async listMedicines(params = {}) {
    const { data } = await api.get('/api/medicines', { params });
    return data;
  },

  async getMedicine(id, params = {}) {
    const { data } = await api.get(`/api/medicines/${id}`, { params });
    return data;
  },

  async createMedicine(payload) {
    const { data } = await api.post('/api/medicines', payload);
    return data;
  },

  async updateMedicine(id, payload) {
    const { data } = await api.put(`/api/medicines/${id}`, payload);
    return data;
  },

  async deleteMedicine(id) {
    const { data } = await api.delete(`/api/medicines/${id}`);
    return data;
  },

  async listPrescriptions(params = {}) {
    const { data } = await api.get('/api/prescriptions', { params });
    return data;
  },

  async getPrescription(id, params = {}) {
    const { data } = await api.get(`/api/prescriptions/${id}`, { params });
    return data;
  },

  async createPrescription(payload) {
    const { data } = await api.post('/api/prescriptions', payload);
    return data;
  },

  async updatePrescription(id, payload) {
    const { data } = await api.put(`/api/prescriptions/${id}`, payload);
    return data;
  },

  async deletePrescription(id) {
    const { data } = await api.delete(`/api/prescriptions/${id}`);
    return data;
  },
};
