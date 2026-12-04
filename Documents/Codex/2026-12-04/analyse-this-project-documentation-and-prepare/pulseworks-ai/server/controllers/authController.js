import bcrypt from 'bcrypt';
import jwt from 'jsonwebtoken';
import User from '../models/User.js';

const tokenFor = (user) => jwt.sign({ sub: user._id, role: user.role }, process.env.JWT_SECRET, { expiresIn: process.env.JWT_EXPIRES_IN || '1d' });
const sendSession = (res, user, status = 200) => res.status(status).json({ data: { token: tokenFor(user), user: user.safe() } });

export async function signup(req, res, next) {
  try {
    const { name, email, password } = req.body;
    if (!name || !email || !password || password.length < 8) return res.status(400).json({ message: 'Name, email, and a password of at least 8 characters are required' });
    if (await User.exists({ email: email.toLowerCase() })) return res.status(409).json({ message: 'An account already exists for this email' });
    const user = await User.create({ name, email, passwordHash: await bcrypt.hash(password, 12) });
    sendSession(res, user, 201);
  } catch (error) { next(error); }
}
export async function login(req, res, next) {
  try {
    const user = await User.findOne({ email: req.body.email?.toLowerCase() });
    if (!user || !(await bcrypt.compare(req.body.password || '', user.passwordHash))) return res.status(401).json({ message: 'Invalid email or password' });
    sendSession(res, user);
  } catch (error) { next(error); }
}
export const me = (req, res) => res.json({ data: req.user.safe() });
export const logout = (_req, res) => res.status(204).send();
