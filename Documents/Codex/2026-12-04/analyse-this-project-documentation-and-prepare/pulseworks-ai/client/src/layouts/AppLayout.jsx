import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useState } from 'react';
import { useAuth } from '../context/AuthContext';

export default function AppLayout() {
  const { user, logout } = useAuth();
  const [query, setQuery] = useState('');
  const navigate = useNavigate();
  const search = (event) => {
    if (event.key === 'Enter') navigate(`/tasks${query.trim() ? `?q=${encodeURIComponent(query.trim())}` : ''}`);
  };
  return <div className="app-shell">
    <div className="system-banner">PulseWorks AI <span>Workspace</span></div>
    <header><Link to="/tasks" className="brand">PulseWorks <em>AI</em></Link>
      <input aria-label="Global search" value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={search} placeholder="Search tasks and press Enter"/>
      <div className="profile"><span className="avatar">{user?.name?.slice(0, 1).toUpperCase()}</span><button onClick={logout}>Log out</button></div>
    </header>
    <aside><p className="nav-label">Workspace</p><NavLink to="/tasks">Tasks</NavLink><NavLink to="/analytics">Analytics</NavLink><p className="nav-label">Account</p><NavLink to="/settings">Settings</NavLink>{user?.role === 'admin' && <NavLink to="/admin">Admin</NavLink>}</aside>
    <section className="content"><Outlet /></section>
  </div>;
}
