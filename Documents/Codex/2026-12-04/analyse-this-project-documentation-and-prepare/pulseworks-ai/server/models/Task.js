import mongoose from 'mongoose';

const attachmentSchema = new mongoose.Schema({
  originalName: { type: String, required: true },
  storedName: { type: String, required: true },
  mimeType: { type: String, enum: ['image/png', 'image/jpeg'], required: true },
  size: { type: Number, required: true },
  path: { type: String, required: true }
}, { timestamps: { createdAt: 'uploadedAt', updatedAt: false } });

const activitySchema = new mongoose.Schema({
  type: String,
  message: String,
  actor: { type: mongoose.Schema.Types.ObjectId, ref: 'User' }
}, { timestamps: { createdAt: true, updatedAt: false } });

const taskSchema = new mongoose.Schema({
  title: { type: String, required: true, trim: true, minlength: 3, maxlength: 120 },
  description: { type: String, trim: true, default: '' },
  status: { type: String, enum: ['todo', 'doing', 'done'], default: 'todo' },
  priority: { type: String, enum: ['low', 'medium', 'high', 'urgent'], default: 'medium' },
  dueDate: Date,
  owner: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  attachments: [attachmentSchema],
  activity: [activitySchema]
}, { timestamps: true });

export default mongoose.model('Task', taskSchema);
