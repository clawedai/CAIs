// Shared logger for all mock services
const fs = require('fs');
const path = require('path');

const LOG_DIR = path.join(__dirname, '..', 'logs');

if (!fs.existsSync(LOG_DIR)) {
    fs.mkdirSync(LOG_DIR, { recursive: true });
}

const serviceName = process.env.SERVICE_NAME || 'unknown';

function log(event, data = {}) {
    const entry = {
        timestamp: new Date().toISOString(),
        service: serviceName,
        event,
        ...data
    };
    const logFile = path.join(LOG_DIR, `${serviceName}.log`);
    fs.appendFileSync(logFile, JSON.stringify(entry) + '\n');
    console.log(`[${serviceName}] ${event}`, JSON.stringify(data).slice(0, 200));
}

function getLogs(since) {
    const logFile = path.join(LOG_DIR, `${serviceName}.log`);
    if (!fs.existsSync(logFile)) return [];
    const lines = fs.readFileSync(logFile, 'utf8').trim().split('\n');
    const entries = lines.filter(l => l).map(l => JSON.parse(l));
    if (since) {
        return entries.filter(e => new Date(e.timestamp) >= new Date(since));
    }
    return entries;
}

function clearLogs() {
    const logFile = path.join(LOG_DIR, `${serviceName}.log`);
    if (fs.existsSync(logFile)) {
        fs.writeFileSync(logFile, '');
    }
}

module.exports = { log, getLogs, clearLogs };
