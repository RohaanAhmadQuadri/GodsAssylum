/**
 * GOD'S ASSYLUM — Authentication Context
 * Provides auth state, login, logout, registration across the app.
 */
import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authAPI } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Fetch current user on mount
  const fetchUser = useCallback(async () => {
    try {
      setLoading(true);
      // First get a CSRF token
      await authAPI.getCSRFToken();
      const userData = await authAPI.getMe();
      setUser(userData);
      setError(null);
    } catch (err) {
      setUser(null);
      // 401 is expected when not logged in
      if (err.status !== 401) {
        console.error('Auth check failed:', err);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchUser();
  }, [fetchUser]);

  const login = async (username, password, totpCode = null) => {
    try {
      setError(null);
      // Ensure fresh CSRF token
      await authAPI.getCSRFToken();
      const result = await authAPI.login(username, password, totpCode);

      if (result.totp_required) {
        return { totpRequired: true };
      }

      // Fetch user data after login
      const userData = await authAPI.getMe();
      setUser(userData);
      return { success: true };
    } catch (err) {
      setError(err.message);
      throw err;
    }
  };

  const logout = async () => {
    try {
      await authAPI.logout();
    } catch (err) {
      // Ignore logout errors
      console.warn('Logout request failed:', err);
    } finally {
      setUser(null);
    }
  };

  const refreshUser = async () => {
    try {
      const userData = await authAPI.getMe();
      setUser(userData);
    } catch (err) {
      setUser(null);
    }
  };

  const value = {
    user,
    loading,
    error,
    isAuthenticated: !!user,
    isAdmin: user?.role === 'admin',
    login,
    logout,
    refreshUser,
    setError,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

export default AuthContext;
