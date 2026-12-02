import api from './api';

export const caregiverService = {
  async getPatients(includePending = true) {
    const { data } = await api.get('/api/caregivers/patients', {
      params: { include_pending: includePending },
    });
    return data;
  },

  async linkPatient(payload) {
    const { data } = await api.post('/api/caregivers/link-patient', payload);
    return data;
  },

  async unlinkPatient(patientId) {
    const { data } = await api.delete(`/api/caregivers/link-patient/${patientId}`);
    return data;
  },

  async getPatientCaregiverLinks() {
    const { data } = await api.get('/api/patients/me/caregiver-links');
    return data;
  },

  async respondToCaregiverLink(linkId, status) {
    const { data } = await api.put(`/api/patients/me/caregiver-links/${linkId}`, { status });
    return data;
  },
};
