import { Link } from 'react-router-dom';
const pretty = (text) => text?.replace(/^./, (c) => c.toUpperCase());
export default function TaskCard({ task }) { return <Link className="task-card" to={`/tasks/${task._id}`}><div className="card-title">{task.title}</div><div><span className={`badge ${task.status}`}>{pretty(task.status)}</span><span className={`priority ${task.priority}`}>{pretty(task.priority)}</span></div><small>{task.dueDate ? `Due ${new Date(task.dueDate).toLocaleDateString()}` : 'No due date'}</small></Link>; }
