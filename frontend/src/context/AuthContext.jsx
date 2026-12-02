import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authService } from '../services/authService';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshProfile = useCallback(async () => {
    const token = localStorage.getItem('medipal_access_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const profile = await authService.getMe();
      setUser(profile);
      return profile;
    } catch {
      localStorage.removeItem('medipal_access_token');
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = async (credentials) => {
    const result = await authService.login(credentials);
    if (result.access_token) {
      localStorage.setItem('medipal_access_token', result.access_token);
      const profile = await authService.getMe();
      setUser(profile);
    }
    return result;
  };

  const register = async (payload) => {
    const result = await authService.register(payload);
    if (result.access_token) {
      localStorage.setItem('medipal_access_token', result.access_token);
      const profile = await authService.getMe();
      setUser(profile);
    }
    return result;
  };

  const verifyOtpLogin = async (payload) => {
    const result = await authService.verifyOtp(payload);
    if (result.access_token) {
      localStorage.setItem('medipal_access_token', result.access_token);
      const profile = await authService.getMe();
      setUser(profile);
    }
    return result;
  };

  const logout = () => {
    localStorage.removeItem('medipal_access_token');
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        verifyOtpLogin,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
