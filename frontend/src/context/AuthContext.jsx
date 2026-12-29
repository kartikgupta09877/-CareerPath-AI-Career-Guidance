import React, { createContext, useContext, useState, useEffect } from 'react';
import api from '../api/client';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    const fetchUser = async () => {
      const token = localStorage.getItem('careerpath_token') ||
                    localStorage.getItem('careerrag_token') ||
                    localStorage.getItem('access_token');
      if (token) {
        try {
          const res = await api.get('/auth/me');
          if (isMounted) {
            setUser(res.data);
          }
        } catch (err) {
          console.error("Failed to authenticate token:", err);
          const currentToken = localStorage.getItem('careerpath_token') ||
                               localStorage.getItem('careerrag_token') ||
                               localStorage.getItem('access_token');
          // Only clear if the stored token is still the same failed token
          if (currentToken === token) {
            localStorage.removeItem('careerpath_token');
            localStorage.removeItem('careerrag_token');
          }
        }
      }
      if (isMounted) setLoading(false);
    };
    fetchUser();
    return () => {
      isMounted = false;
    };
  }, []);

  const login = async (email, password) => {
    const res = await api.post('/auth/login', { email, password });
    const { access_token, user: userData } = res.data;
    localStorage.setItem('careerpath_token', access_token);
    setUser(userData);
    return userData;
  };

  const register = async (email, password, full_name) => {
    const res = await api.post('/auth/register', { email, password, full_name });
    const { access_token, user: userData } = res.data;
    localStorage.setItem('careerpath_token', access_token);
    setUser(userData);
    return userData;
  };

  const logout = () => {
    localStorage.removeItem('careerpath_token');
    localStorage.removeItem('careerrag_token');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
