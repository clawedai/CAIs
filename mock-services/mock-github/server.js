// Simulates GitHub API — receives webhooks from n8n, simulates OAuth
const express = require('express');
const path = require('path');
const fs = require('fs');

const app = express();
app.use(express.json());

// ── Health check ──────────────────────────────────────────────────────
app.get('/health', (req, res) => {
    res.json({ service: 'mock-github', status: 'ok' });
});

// ── OAuth Authorization ──────────────────────────────────────────────
app.get('/oauth/authorize', (req, res) => {
    const { client_id, redirect_uri, scope, state } = req.query;
    res.redirect(`/oauth/callback?code=mock-github-code-789&state=${state}`);
});

// ── OAuth Token Exchange ─────────────────────────────────────────────
app.post('/oauth/token', (req, res) => {
    const { code, client_id, client_secret } = req.body;
    res.json({
        access_token: 'gho_mock-github-token-' + Date.now(),
        token_type: 'Bearer',
        scope: 'repo,issues,notifications'
    });
});

// ── Create Issue (what n8n calls for GitHub workflow) ────────────────
app.post('/repos/mock-org/mock-repo/issues', (req, res) => {
    const auth = req.headers.authorization || '';
    const { title, body } = req.body;

    const loggerPath = path.join(__dirname, '..', 'logs', 'mock-github.log');
    fs.appendFileSync(loggerPath, JSON.stringify({
        timestamp: new Date().toISOString(),
        service: 'mock-github',
        event: 'issue_created',
        title,
        body: body?.slice(0, 200),
        token_prefix: auth.replace('Bearer ', '')?.slice(0, 20)
    }) + '\n');

    res.json({
        id: Date.now(),
        number: Math.floor(Math.random() * 9000) + 1000,
        title: title || 'Untitled',
        state: 'open',
        html_url: 'https://github.com/mock-org/mock-repo/issues/' + Math.floor(Math.random() * 9000 + 1000)
    });
});

// ── Webhook receiver (GitHub sends events here) ──────────────────────
app.post('/webhook', (req, res) => {
    const payload = req.body;

    const loggerPath = path.join(__dirname, '..', 'logs', 'mock-github.log');
    fs.appendFileSync(loggerPath, JSON.stringify({
        timestamp: new Date().toISOString(),
        service: 'mock-github',
        event: 'webhook_received',
        action: payload.action,
        payload: JSON.stringify(payload).slice(0, 500)
    }) + '\n');

    res.json({ ok: true });
});

const PORT = process.env.PORT || 3003;
app.listen(PORT, () => {
    console.log(`Mock GitHub running on port ${PORT}`);
});
