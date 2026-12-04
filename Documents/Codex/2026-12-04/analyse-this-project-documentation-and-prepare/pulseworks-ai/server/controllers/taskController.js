import fs from 'node:fs/promises';
import path from 'node:path';
import Task from '../models/Task.js';

const permitted = (task, user) => user.role === 'admin' || task.owner.equals(user._id);
const activity = (type, message, actor) => ({ type, message, actor });
async function findAllowed(id, user, res) {
  const task = await Task.findById(id);
  if (!task) { res.status(404).json({ message: 'Task not found' }); return null; }
  if (!permitted(task, user)) { res.status(403).json({ message: 'You do not have access to this task' }); return null; }
  return task;
}
export async function listTasks(req, res, next) {
  try {
    const filter = req.user.role === 'admin' ? {} : { owner: req.user._id };
  if (req.query.status) filter.status = req.query.status;
    if (req.query.priority) filter.priority = req.query.priority;
  if (req.query.q?.trim()) filter.title = { $regex: req.query.q.trim(), $options: 'i' };
    const data = await Task.find(filter).sort({ updatedAt: -1 }).populate('owner', 'name email role');
    res.json({ data });
  } catch (error) { next(error); }
}
export async function createTask(req, res, next) {
  try {
    const task = await Task.create({ ...req.body, owner: req.user._id, activity: [activity('created', 'Task created', req.user._id)] });
    res.status(201).json({ data: task });
  } catch (error) { next(error); }
}
export async function getTask(req, res, next) { try { const task = await findAllowed(req.params.id, req.user, res); if (task) res.json({ data: task }); } catch (error) { next(error); } }
export async function updateTask(req, res, next) {
  try {
    const task = await findAllowed(req.params.id, req.user, res); if (!task) return;
    ['title', 'description', 'status', 'priority', 'dueDate'].forEach((key) => { if (req.body[key] !== undefined) task[key] = req.body[key]; });
    task.activity.push(activity('updated', 'Task details updated', req.user._id));
    await task.save(); res.json({ data: task });
  } catch (error) { next(error); }
}
export async function deleteTask(req, res, next) {
  try {
    const task = await findAllowed(req.params.id, req.user, res); if (!task) return;
    await Promise.all(task.attachments.map((item) => fs.unlink(path.resolve(item.path)).catch(() => { })));
    await task.deleteOne(); res.status(204).send();
  } catch (error) { next(error); }
}
export async function addAttachment(req, res, next) {
  try {
    if (!req.file) return res.status(400).json({ message: 'A PNG or JPEG file is required' });
    const task = await findAllowed(req.params.id, req.user, res); if (!task) { await fs.unlink(req.file.path).catch(() => { }); return; }
    task.attachments.push({ originalName: req.file.originalname, storedName: req.file.filename, mimeType: req.file.mimetype, size: req.file.size, path: req.file.path });
    task.activity.push(activity('attachment-added', `Added ${req.file.originalname}`, req.user._id)); await task.save();
    res.status(201).json({ data: task });
  } catch (error) { next(error); }
}
export async function removeAttachment(req, res, next) {
  try {
    const task = await findAllowed(req.params.id, req.user, res); if (!task) return;
    const item = task.attachments.id(req.params.attachmentId); if (!item) return res.status(404).json({ message: 'Attachment not found' });
    await fs.unlink(path.resolve(item.path)).catch(() => { }); const name = item.originalName; item.deleteOne(); task.activity.push(activity('attachment-removed', `Removed ${name}`, req.user._id)); await task.save();
    res.status(204).send();
  } catch (error) { next(error); }
}
