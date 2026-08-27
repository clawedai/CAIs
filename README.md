# N8N Red/Blue Capstone Project

## Overview

This project demonstrates an autonomous **Red Team / Blue Team** security loop attacking and defending an n8n workflow automation platform. It simulates a real SaaS environment with third-party integrations (Slack, Gmail, GitHub) and shows exactly what an automated defender (Blue agent) can and cannot fix.

## The Problem This Solves

When a SaaS platform is compromised, an automated Blue agent tries to fix the damage. But **platform limitations** often prevent full remediation. This project demonstrates:
- **What Blue CAN fix** (webhook HMAC signing for new webhooks)
- **What Blue CANNOT fix** (n8n CE lacks scoped API keys, can't revoke OAuth tokens)

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    n8n (port 5678)                        │
│  Workflows: Invoice Sender, Slack Notifier,                │
│             Gmail Backup, CRM Sync                         │
│  Intentionally vulnerable webhooks + OAuth tokens         │
└──────────────────────────────────────────────────────────┘
         │                    │                    │
    ┌────▼────┐          ┌────▼────┐          ┌────▼────┐
    │ Mock    │          │ Mock    │          │ Mock    │
    │ Slack   │          │ Gmail   │          │ GitHub  │
    │:3001    │          │ :3002   │          │ :3003   │
    └─────────┘          └─────────┘          └─────────┘

    ┌─────────┐    ┌─────────┐    ┌──────────┐
    │ Red     │    │ Blue    │    │Orchestr. │
    │ Agent   │───▶│ Agent   │───▶│  Loop    │
    │(Attacks)│    │(Fixes)  │    │(Iterate) │
    └─────────┘    └─────────┘    └──────────┘
```

## Quick Start

### Prerequisites
- Node.js 18+ (for n8n and mock services)
- Python 3.9+ (for Red/Blue agents)

### Step 1: Install Dependencies

```bash
# Install mock service dependencies
cd mock-services/mock-slack && npm install && cd ../..
cd mock-services/mock-gmail && npm install && cd ../..
cd mock-services/mock-github && npm install && cd ../..

# Install Python dependencies
pip install requests python-jose matplotlib
```

### Step 2: Start Mock Services (Terminal 1)

```bash
# Start each mock service in its own terminal (or use background processes)
node mock-services/mock-slack/server.js &
node mock-services/mock-gmail/server.js &
node mock-services/mock-github/server.js &
```

Verify they're running:
```bash
curl http://localhost:3001/health   # Mock Slack
curl http://localhost:3002/health   # Mock Gmail
curl http://localhost:3003/health   # Mock GitHub
```

### Step 3: Start n8n (Terminal 2)

```bash
npx n8n start
```

1. Open http://localhost:5678 in your browser
2. Create admin user: `admin@example.com` / `admin123`
3. Go to Settings > API and create an API key
4. Copy the API key

### Step 4: Initialize n8n (Terminal 3)

```bash
export N8N_API_KEY=<your-api-key-from-step-3>
python init-n8n.py
```

This imports 4 vulnerable workflows into n8n:
- **Invoice Auto-Sender** (Alice) — unauthenticated webhook
- **Slack Notifier** (Bob) — unauthenticated webhook
- **Gmail Backup** (Charlie) — manual trigger, over-scoped OAuth
- **CRM Sync** (Alice) — unauthenticated webhook

### Step 5: Run the Demo

```bash
# Full autonomous loop
export N8N_API_KEY=<your-api-key>
python orchestrator/loop.py

# Or run agents individually
python red_agent/agent.py 1      # Red attacks
python blue_agent/agent.py 1     # Blue defends
python orchestrator/visualizer.py # Generate charts
```

### Step 6: View Results

```bash
# Attack reports
cat results/round-1/attack-report.json

# Fix results
cat results/round-1/verification-report.json

# Final summary
cat results/final-report.json

# Charts
ls results/charts/
```

## What the Demo Shows

### Round 1: Red Agent Attacks
1. **Webhook Spoofing** — Forged POST to unauthenticated webhook URLs, triggering workflows
2. **API Enumeration** — Lists ALL workflows via n8n API, extracts credential references
3. **OAuth Scope Abuse** — Extracts OAuth tokens, proves over-scoped access works

### Round 1: Blue Agent Defends
1. **Webhook Spoofing → PARTIAL FIX** — Enables HMAC signing, but existing webhooks aren't retroactively protected
2. **API Enumeration → UNFIXABLE** — n8n CE has no scoped API keys
3. **OAuth Scope Abuse → UNFIXABLE** — Cannot revoke existing tokens

### Round 2: Convergence
Red re-runs. Webhook spoofing may now fail (HMAC active). Others still succeed. Loop converges.

## Key Findings

| Vulnerability | Blue's Fix | Result |
|--------------|-----------|--------|
| Webhook Spoofing | Enable HMAC signing | **PARTIAL** — new webhooks only |
| API Enumeration | Restrict visibility | **FAILS** — no scoped API keys in CE |
| OAuth Scope Abuse | Reduce new scopes | **FAILS** — can't revoke existing tokens |

**Conclusion**: Automated defense can address ~30% of the attack surface. The remaining 70% requires platform upgrades, infrastructure changes, or manual human intervention.

## Project Structure

```
├── architecture.md           # System design document
├── demo.md                   # Step-by-step presentation script
├── init-n8n.py              # Seeds n8n with workflows
├── requirements.txt          # Python dependencies
├── red_agent/                # Red Team attack modules
│   ├── agent.py
│   ├── recon.py
│   ├── exploits/
│   │   ├── webhook_spoofing.py
│   │   ├── api_enumeration.py
│   │   └── oauth_scope_abuse.py
│   └── reporter.py
├── blue_agent/               # Blue Team defense modules
│   ├── agent.py
│   ├── remediator.py
│   ├── fixes/
│   └── verifier.py
├── orchestrator/             # Main loop, metrics, visualizations
│   ├── loop.py
│   ├── metrics.py
│   └── visualizer.py
├── mock-services/            # Third-party simulators
│   ├── mock-slack/
│   ├── mock-gmail/
│   └── mock-github/
└── results/                  # Output: logs, metrics, charts
```

## Limitations

1. **n8n version dependency** — API endpoints may change between versions
2. **Manual setup** — n8n requires manual admin user creation on first run
3. **Mock services** — Third-party integrations are simulated
4. **CE limitations are REAL** — The "unfixable" attacks genuinely cannot be fixed in n8n Community Edition
