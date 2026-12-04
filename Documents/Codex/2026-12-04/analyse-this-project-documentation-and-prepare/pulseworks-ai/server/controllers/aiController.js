import { GoogleGenAI } from '@google/genai';
import Task from '../models/Task.js';

async function getTaskForUser(id, user, res) {
  const task = await Task.findById(id);
  if (!task) { res.status(404).json({ message: 'Task not found' }); return null; }
  if (user.role !== 'admin' && !task.owner.equals(user._id)) { res.status(403).json({ message: 'You do not have access to this task' }); return null; }
  return task;
}

function getAI(res) {
  if (!process.env.GEMINI_API_KEY) {
    res.status(503).json({ message: 'AI is not configured. Add GEMINI_API_KEY to server/.env, then restart the server.' });
    return null;
  }
  return new GoogleGenAI({ apiKey: process.env.GEMINI_API_KEY });
}

function sendAIError(error, res, next) {
  const message = String(error?.message || '');
  console.error('Gemini request failed:', { status: error?.status, message });
  if (message.includes('fetch failed')) {
    return res.status(502).json({ message: 'Could not reach Gemini. Check your internet connection, firewall, and that the API key is enabled for the Gemini Developer API.' });
  }
  if (error?.status === 401 || error?.status === 403 || (error?.status === 400 && /api[_ ]?key/i.test(message))) {
    return res.status(502).json({ message: 'Gemini rejected the API key. Create or select a valid key in Google AI Studio, save it as GEMINI_API_KEY, and restart the server.' });
  }
  if (error?.status === 429) {
    return res.status(429).json({ message: 'Gemini quota has been reached. Check the Google AI Studio project quota or try again later.' });
  }
  if (error?.status === 400 || error?.status === 404) {
    return res.status(502).json({ message: 'Gemini could not use the configured model. Confirm GEMINI_MODEL=gemini-3.5-flash-lite in server/.env, then restart the server.' });
  }
  next(error);
}

const taskContext = (task) => `Task title: ${task.title}\nDescription: ${task.description || '(none)'}\nStatus: ${task.status}\nPriority: ${task.priority}\nDue date: ${task.dueDate?.toISOString().slice(0, 10) || '(none)'}\nAttachments: ${task.attachments.map((item) => item.originalName).join(', ') || '(none)'}`;

async function generateWithAvailableModel(ai, contents) {
  // Google AI Studio availability differs by project and region. Try the
  // configured model first, followed by stable Flash alternatives.
  const models = [...new Set([process.env.GEMINI_MODEL, 'gemini-3.5-flash-lite', 'gemini-3.5-flash'].filter(Boolean))];
  let lastError;
  for (const model of models) {
    try { return await ai.models.generateContent({ model, contents }); }
    catch (error) {
      lastError = error;
      if (error?.status !== 400 && error?.status !== 404) throw error;
    }
  }
  throw lastError;
}

export async function summarizeTask(req, res, next) {
  try {
    const task = await getTaskForUser(req.params.id, req.user, res); if (!task) return;
    const ai = getAI(res); if (!ai) return;
    const response = await generateWithAvailableModel(ai, `You are a concise project coordinator. Summarise this task in 3 short bullet points: current purpose, next practical action, and risk/blocker. Do not invent details.\n\n${taskContext(task)}`);
    res.json({ data: { text: response.text || 'No summary returned.' } });
  } catch (error) { sendAIError(error, res, next); }
}

export async function askTask(req, res, next) {
  try {
    const question = req.body.question?.trim();
    if (!question) return res.status(400).json({ message: 'Enter a question first.' });
    const task = await getTaskForUser(req.params.id, req.user, res); if (!task) return;
    const ai = getAI(res); if (!ai) return;
    const response = await generateWithAvailableModel(ai, `Answer the question only from the task context below. If it is not in the context, say that clearly. Note: attachment contents are not read; only their filenames are available.\n\n${taskContext(task)}\n\nQuestion: ${question}`);
    res.json({ data: { text: response.text || 'No answer returned.', sources: task.attachments.map((item) => item.originalName) } });
  } catch (error) { sendAIError(error, res, next); }
}
