# PulseWorks AI

## Run locally

1. Start MongoDB Community Server.
2. Copy `server/.env.example` to `server/.env` and choose a strong JWT secret.
3. Run `npm install`, `npm --prefix server install`, and `npm --prefix client install`.
4. Run `npm run dev` and open `http://localhost:5173`.

Connect Compass to `mongodb://127.0.0.1:27017/pulseworks_ai`.

## Enable Gemini AI summaries

1. Create an API key in Google AI Studio: https://aistudio.google.com/app/apikey
2. Add it only to `server/.env` - never to a `client/.env` file or source code:

```dotenv
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

3. Restart `npm run dev` after saving the file.

The key stays on the Express server. The browser sends task requests to the local API; it never receives or stores your Gemini key. AI summaries use task text and attachment filenames only, not uploaded image contents.
