/**
 * Vercel Serverless Function for ENDO-TWIN NEXUS Showcase Chatbot.
 *
 * Deploy with Vercel Root Directory = "showcase".
 * Set GEMINI_API_KEY (and optionally GEMINI_MODEL) in Vercel Project Settings -> Environment Variables.
 * Zero external npm dependencies (uses Node.js built-in fetch).
 */

const DEFAULT_MODEL = 'gemini-3.5-flash-lite';
const GEMINI_URL = (model) =>
  `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`;

const SYSTEM_PROMPT =
  "You are the friendly, concise AI assistant for ENDO-TWIN NEXUS, a multimodal " +
  "Digital Hormone Twin research prototype for women's endocrine health. " +
  "Core facts about ENDO-TWIN NEXUS: " +
  "(1) Tracks continuous 28-day personal baselines across 5 disease branches: " +
  "PCOS (Rotterdam 2023), Endometriosis, Thyroid, Diabetes / Insulin Resistance, and Autonomic POTS. " +
  "(2) Uses an ESP32-S3 wearable (PPG/HRV, BBT temperature, EDA/GSR) alongside local SQLite storage, " +
  "FHIR R4 export, SHAP feature attributions, DiCE counterfactuals, and MAPIE conformal uncertainty gating. " +
  "(3) Emphasizes honest AI evaluation (leakage-free nested CV, strict PASS/FAIL gates) and privacy-first " +
  "local-first patient data isolation. " +
  "CRITICAL SAFETY RULE: ENDO-TWIN NEXUS is a research and risk-screening prototype and is NOT a medical " +
  "device. Never claim to diagnose, prescribe, or replace a licensed clinician. " +
  "Keep answers warm, clear, accurate, and concise (typically 2-5 short sentences or brief bullet points).";

// Lightweight per-instance rate limiter (20 requests / 60s per IP)
const rateBuckets = new Map();
const WINDOW_MS = 60_000;
const MAX_REQ_PER_WINDOW = 20;

function isRateLimited(ip) {
  const now = Date.now();
  const entry = rateBuckets.get(ip);
  if (!entry || now - entry.start > WINDOW_MS) {
    rateBuckets.set(ip, { start: now, count: 1 });
    return false;
  }
  entry.count += 1;
  return entry.count > MAX_REQ_PER_WINDOW;
}

module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');

  if (req.method === 'GET') {
    const apiKey = (process.env.GEMINI_API_KEY || '').trim();
    const model = (process.env.GEMINI_MODEL || DEFAULT_MODEL).trim() || DEFAULT_MODEL;
    return res.status(200).json({ gemini_configured: Boolean(apiKey), model });
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const ip =
    (req.headers['x-forwarded-for'] || '').toString().split(',')[0].trim() ||
    req.socket?.remoteAddress ||
    'unknown';
  if (isRateLimited(ip)) {
    return res.status(429).json({ error: 'Too many requests. Please wait a moment.' });
  }

  const apiKey = (process.env.GEMINI_API_KEY || '').trim();
  const model = (process.env.GEMINI_MODEL || DEFAULT_MODEL).trim() || DEFAULT_MODEL;
  if (!apiKey) {
    return res.status(503).json({ error: 'GEMINI_API_KEY is not configured.' });
  }

  let body = req.body;
  if (typeof body === 'string') {
    try {
      body = JSON.parse(body);
    } catch {
      return res.status(400).json({ error: 'Invalid JSON body' });
    }
  }
  body = body || {};

  const message = String(body.message || '').trim();
  if (!message) {
    return res.status(400).json({ error: 'Message cannot be empty' });
  }

  const history = Array.isArray(body.history) ? body.history.slice(-10) : [];
  const contents = [];
  for (const turn of history) {
    if (!turn || typeof turn !== 'object') continue;
    const role = turn.role === 'model' || turn.role === 'assistant' ? 'model' : 'user';
    const text = String(turn.text || '').trim();
    if (text) {
      contents.push({ role, parts: [{ text: text.slice(0, 2000) }] });
    }
  }
  contents.push({ role: 'user', parts: [{ text: message.slice(0, 4000) }] });

  try {
    const upstream = await fetch(GEMINI_URL(model), {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-goog-api-key': apiKey,
      },
      body: JSON.stringify({
        system_instruction: { parts: [{ text: SYSTEM_PROMPT }] },
        contents,
        generationConfig: {
          temperature: 0.6,
          maxOutputTokens: 512,
        },
      }),
    });

    const data = await upstream.json().catch(() => ({}));
    if (!upstream.ok) {
      const msg = data?.error?.message || `Gemini HTTP ${upstream.status}`;
      return res.status(502).json({ error: msg });
    }

    const parts = data?.candidates?.[0]?.content?.parts || [];
    const reply = parts.map((p) => (p && typeof p.text === 'string' ? p.text : '')).join('').trim();
    if (!reply) {
      return res.status(502).json({ error: 'Gemini returned an empty response' });
    }

    return res.status(200).json({ reply, model });
  } catch (err) {
    return res.status(502).json({ error: `Gemini request failed: ${err.message || err}` });
  }
};
