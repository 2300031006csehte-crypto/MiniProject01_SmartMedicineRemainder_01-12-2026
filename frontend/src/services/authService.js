import { createClient } from '@supabase/supabase-js';
import api from './api';

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;

export const supabaseClient =
  supabaseUrl && supabaseAnonKey && !supabaseUrl.includes('your-project-ref')
    ? createClient(supabaseUrl, supabaseAnonKey)
    : null;

export const authService = {
  async register(payload) {
    const { data } = await api.post('/api/auth/register', payload);
    return data;
  },

  async login(payload) {
    const { data } = await api.post('/api/auth/login', payload);
    return data;
  },

  async forgotPassword(email) {
    const { data } = await api.post('/api/auth/forgot-password', { email });
    return data;
  },

  async resendVerification(email) {
    const { data } = await api.post('/api/auth/resend-verification', { email });
    return data;
  },

  async sendOtp(email) {
    const { data } = await api.post('/api/auth/send-otp', { email });
    return data;
  },

  async verifyOtp(payload) {
    const { data } = await api.post('/api/auth/verify-otp', payload);
    return data;
  },

  async updatePasswordWithRecovery(newPassword) {
    if (!supabaseClient) {
      throw new Error(
        'Supabase client environment variables (VITE_SUPABASE_URL / VITE_SUPABASE_ANON_KEY) are not configured.'
      );
    }
    const { error } = await supabaseClient.auth.updateUser({ password: newPassword });
    if (error) throw error;
    return { message: 'Your password has been updated successfully.' };
  },

  async getMe() {
    const { data } = await api.get('/api/users/me');
    return data;
  },

  async updateMe(payload) {
    const { data } = await api.put('/api/users/me', payload);
    return data;
  },
};
