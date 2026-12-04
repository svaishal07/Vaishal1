import { useEffect, useMemo, useState } from 'react';
import api from '../services/api';

export default function AnalyticsPage() {
  const [tasks, setTasks] = useState([]); const [error, setError] = useState('');
  useEffect(() => { api.get('/tasks').then((r) => setTasks(r.data.data)).catch((e) => setError(e.response?.data?.message || 'Could not load analytics')); }, []);
  const stats = useMemo(() => ({ total: tasks.length, done: tasks.filter((t) => t.status === 'done').length, active: tasks.filter((t) => t.status === 'doing').length, urgent: tasks.filter((t) => t.priority === 'urgent').length }), [tasks]);
  const progress = stats.total ? Math.round((stats.done / stats.total) * 100) : 0;
  return <><div className="page-heading"><div><p className="eyebrow">Overview</p><h1>Analytics</h1><p>A quick view of your workload and completion pace.</p></div></div>{error && <p className="error">{error}</p>}<div className="stat-grid">{[['Total tasks',stats.total],['In progress',stats.active],['Completed',stats.done],['Urgent',stats.urgent]].map(([label,value]) => <article key={label} className="stat"><span>{label}</span><strong>{value}</strong></article>)}</div><section className="insight"><div><p className="eyebrow">Completion</p><h2>{progress}% complete</h2><p>{stats.done} of {stats.total} tasks are complete.</p></div><div className="progress"><span style={{ width: `${progress}%` }}/></div></section></>;
}
