import User from '../models/User.js';
export async function listUsers(req, res, next) {
  try {
    const page = Math.max(Number(req.query.page) || 1, 1); const limit = Math.min(Math.max(Number(req.query.limit) || 20, 1), 100);
    const [users, total] = await Promise.all([User.find().sort({ createdAt: -1 }).skip((page - 1) * limit).limit(limit), User.countDocuments()]);
    res.json({ data: users.map((user) => user.safe()), meta: { page, limit, total } });
  } catch (error) { next(error); }
}
