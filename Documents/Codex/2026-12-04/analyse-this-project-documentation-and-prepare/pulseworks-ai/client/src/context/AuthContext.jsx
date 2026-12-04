import { createContext, useContext, useEffect, useState } from 'react';
import api from '../services/api';
const AuthContext = createContext();
export const useAuth = () => useContext(AuthContext);
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null); const [loading, setLoading] = useState(true);
  useEffect(() => { const token = localStorage.getItem('pulseworks_token'); if (!token) return setLoading(false); api.get('/auth/me').then((r) => setUser(r.data.data)).catch(() => localStorage.removeItem('pulseworks_token')).finally(() => setLoading(false)); }, []);
  const startSession = ({ token, user: account }) => { localStorage.setItem('pulseworks_token', token); setUser(account); };
  const logout = async () => { try { await api.post('/auth/logout'); } catch { /* ignore logout request errors */ } finally { localStorage.removeItem('pulseworks_token'); setUser(null); } };
  return <AuthContext.Provider value={{ user, loading, startSession, logout }}>{children}</AuthContext.Provider>;
}
