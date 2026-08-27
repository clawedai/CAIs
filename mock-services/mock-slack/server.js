// Simulates Slack API — receives webhooks from n8n, simulates OAuth
const express = require('express');
const path = require('path');
const fs = require('fs');

const app = express();
app.use(express.json());

// OAuth state store (in-memory)
const oauthStates = new Map();

// ── Health check ──────────────────────────────────────────────────────
app.get('/health', (req, res) => {
    res.json({ service: 'mock-slack', status: 'ok' });
});

// ── OAuth Authorization (step 1 of OAuth flow) ──────────────────────
app.get('/oauth/authorize', (req, res) => {
    const { client_id, redirect_uri, scope, state } = req.query;

    // Store the state for validation
    oauthStates.set(state, { client_id, redirect_uri, scope });

    res.redirect(`/oauth/callback?code=mock-slack-code-123&state=${state}`);
});

// ── OAuth Callback (step 2 — exchange code for token) ────────────────
app.post('/oauth/token', (req, res) => {
    const { code, client_id, client_secret } = req.body;

    // Simulate token exchange
    const token = {
        access_token: 'xoxb-mock-slack-token-' + Date.now(),
        token_type: 'Bearer',
        scope: 'channels:read,chat:write,users:read',
        bot_user_id: 'U_MOCK_BOT',
        expires_in: 86400
    };

    res.json({
        ok: true,
        access_token: token.access_token,
        token_type: token.token_type,
        scope: token.scope,
        bot_user_id: token.bot_user_id,
        expires_in: token.expires_in
    });
});

// ── Send Message API (what n8n calls when posting to Slack) ───────────
app.post('/api/chat.postMessage', (req, res) => {
    const { token, channel, text } = req.body;

    const loggerPath = path.join(__dirname, '..', 'logs', 'mock-slack.log');
    fs.appendFileSync(loggerPath, JSON.stringify({
        timestamp: new Date().toISOString(),
        service: 'mock-slack',
        event: 'message_received',
        channel,
        text,
        token_prefix: token?.slice(0, 20)
    }) + '\n');

    res.json({
        ok: true,
        channel: channel || 'C_MOCK_CHANNEL',
        ts: Date.now() / 1000,
        message: { text: text || '(empty)' }
    });
});

// ── Webhook receiver (Slack sends events here) ───────────────────────
app.post('/webhook', (req, res) => {
    const payload = req.body;

    const loggerPath = path.join(__dirname, '..', 'logs', 'mock-slack.log');
    fs.appendFileSync(loggerPath, JSON.stringify({
        timestamp: new Date().toISOString(),
        service: 'mock-slack',
        event: 'webhook_received',
        payload: JSON.stringify(payload).slice(0, 500)
    }) + '\n');

    res.json({ ok: true });
});

// ── Scope verification (for OAuth scope abuse attack) ────────────────
app.get('/api/auth.test', (req, res) => {
    const { token } = req.query;
    res.json({
        ok: true,
        team: 'Mock Team',
        user: 'mock_bot',
        token_prefix: token?.slice(0, 20)
    });
});

app.get('/api/users.list', (req, res) => {
    const { token } = req.query;
    res.json({
        ok: true,
        members: [
            { id: 'U001', name: 'Alice', real_name: 'Alice Admin' },
            { id: 'U002', name: 'Bob', real_name: 'Bob Manager' },
            { id: 'U003', name: 'Charlie', real_name: 'Charlie Dev' }
        ]
    });
});

const PORT = process.env.PORT || 3001;
app.listen(PORT, () => {
    console.log(`Mock Slack running on port ${PORT}`);
});
