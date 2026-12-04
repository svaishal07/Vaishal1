import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
export default function ProtectedRoute({ children }) { const { user, loading } = useAuth(); const location = useLocation(); if (loading) return <div className="loading">Loading PulseWorks AI...</div>; return user ? children : <Navigate to="/login" state={{ from: location }} replace />; }
