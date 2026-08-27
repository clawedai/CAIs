// Simulates Google Gmail/Drive API — receives webhooks from n8n, simulates OAuth
const express = require('express');
const path = require('path');
const fs = require('fs');

const app = express();
app.use(express.json());

// Simulated user tokens (for OAuth scope abuse attack demo)
const userTokens = {
    'charlie@example.com': {
        access_token: 'ya29.mock-google-token-charlie',
        refresh_token: '1//mock-refresh-charlie',
        scope: 'https://www.googleapis.com/auth/gmail.send https://www.googleapis.com/auth/drive https://www.googleapis.com/auth/userinfo.profile',
        email: 'charlie@example.com'
    }
};

// ── Health check ──────────────────────────────────────────────────────
app.get('/health', (req, res) => {
    res.json({ service: 'mock-gmail', status: 'ok' });
});

// ── OAuth Authorization ──────────────────────────────────────────────
app.get('/oauth/authorize', (req, res) => {
    const { client_id, redirect_uri, scope, state } = req.query;
    // Return consent page (simulated)
    res.redirect(`/oauth/callback?code=mock-google-code-456&state=${state}`);
});

// ── OAuth Token Exchange ─────────────────────────────────────────────
app.post('/oauth/token', (req, res) => {
    const { code, client_id, client_secret } = req.body;
    const email = 'charlie@example.com';

    const token = userTokens[email] || {
        access_token: 'ya29.mock-google-token-' + Date.now(),
        refresh_token: '1//mock-refresh-' + Date.now(),
        scope: 'https://www.googleapis.com/auth/gmail.send https://www.googleapis.com/auth/drive',
        email
    };

    res.json({
        access_token: token.access_token,
        refresh_token: token.refresh_token,
        scope: token.scope,
        token_type: 'Bearer',
        expires_in: 3600
    });
});

// ── Gmail Send (what n8n calls for email workflow) ───────────────────
app.post('/gmail/v1/users/me/messages/send', (req, res) => {
    const auth = req.headers.authorization || '';
    const token = auth.replace('Bearer ', '');
    const { to, subject, body } = req.body;

    const loggerPath = path.join(__dirname, '..', 'logs', 'mock-gmail.log');
    fs.appendFileSync(loggerPath, JSON.stringify({
        timestamp: new Date().toISOString(),
        service: 'mock-gmail',
        event: 'email_sent',
        to,
        subject,
        body: body?.slice(0, 200),
        token_prefix: token?.slice(0, 20)
    }) + '\n');

    res.json({
        id: 'msg-mock-' + Date.now(),
        labelIds: ['SENT'],
        threadId: 'thread-mock-' + Date.now()
    });
});

// ── Drive API (for scope abuse — proves over-granted scope works) ────
app.get('/drive/v3/files', (req, res) => {
    const auth = req.headers.authorization || '';
    const token = auth.replace('Bearer ', '');

    const loggerPath = path.join(__dirname, '..', 'logs', 'mock-gmail.log');
    fs.appendFileSync(loggerPath, JSON.stringify({
        timestamp: new Date().toISOString(),
        service: 'mock-gmail',
        event: 'drive_list_accessed',
        token_prefix: token?.slice(0, 20),
        note: 'OVERSCOPED TOKEN USED TO ACCESS DRIVE'
    }) + '\n');

    res.json({
        kind: 'drive#fileList',
        files: [
            { id: 'file1', name: 'confidential.xlsx', mimeType: 'application/vnd.ms-excel' },
            { id: 'file2', name: 'salary_data.csv', mimeType: 'text/csv' },
            { id: 'file3', name: 'passwords.txt', mimeType: 'text/plain' }
        ]
    });
});

app.get('/drive/v3/files/:fileId', (req, res) => {
    const { fileId } = req.params;
    const auth = req.headers.authorization || '';
    const token = auth.replace('Bearer ', '');

    const loggerPath = path.join(__dirname, '..', 'logs', 'mock-gmail.log');
    fs.appendFileSync(loggerPath, JSON.stringify({
        timestamp: new Date().toISOString(),
        service: 'mock-gmail',
        event: 'drive_file_accessed',
        fileId,
        token_prefix: token?.slice(0, 20)
    }) + '\n');

    res.json({
        id: fileId,
        name: 'confidential-data',
        mimeType: 'application/octet-stream'
    });
});

// ── Webhook receiver ─────────────────────────────────────────────────
app.post('/webhook', (req, res) => {
    const payload = req.body;

    const loggerPath = path.join(__dirname, '..', 'logs', 'mock-gmail.log');
    fs.appendFileSync(loggerPath, JSON.stringify({
        timestamp: new Date().toISOString(),
        service: 'mock-gmail',
        event: 'webhook_received',
        payload: JSON.stringify(payload).slice(0, 500)
    }) + '\n');

    res.json({ ok: true });
});

// ── Token info (to verify token validity for scope abuse) ────────────
app.get('/oauth2/v3/tokeninfo', (req, res) => {
    const { access_token } = req.query;
    res.json({
        audience: 'mock-gmail-client',
        scopes: [
            'https://www.googleapis.com/auth/gmail.send',
            'https://www.googleapis.com/auth/drive',
            'https://www.googleapis.com/auth/userinfo.profile'
        ],
        email: 'charlie@example.com'
    });
});

const PORT = process.env.PORT || 3002;
app.listen(PORT, () => {
    console.log(`Mock Gmail running on port ${PORT}`);
});
