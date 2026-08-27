# Architecture Design Document

## 1. System Overview

This capstone project demonstrates an autonomous Red Team / Blue Team security loop against an n8n workflow automation platform. The system consists of:

1. **n8n Instance** — The target SaaS environment with intentionally vulnerable workflows
2. **3 Mock Services** — Simulated third-party platforms (Slack, Gmail, GitHub)
3. **Red Agent** — Autonomous attacker that discovers and exploits vulnerabilities
4. **Blue Agent** — Autonomous defender that attempts to remediate using only n8n's native configuration
5. **Orchestrator** — Iteration engine that runs Red → Blue → Verify cycles until convergence

## 2. Red Agent Design

### Pipeline: Reconnaissance → Exploitation → Reporting

```
┌──────────┐    ┌───────────┐    ┌──────────────┐
│  Recon   │───▶│ Exploits  │───▶│   Reporter   │
│(enumerate│    │(3 attacks)│    │(JSON report) │
│ surface) │    │           │    │              │
└──────────┘    └───────────┘    └──────────────┘
```

**Reconnaissance (`recon.py`)**:
- Calls `GET /api/v1/workflows` → all workflows in workspace
- Calls `GET /api/v1/credentials` → all credential references
- Calls `GET /api/v1/oauth/connections` → OAuth connections with scopes
- Calls `GET /api/v1/users` → workspace users
- Output: structured attack surface map

**Exploits**:
1. `webhook_spoofing.py` — Forged POST to unauthenticated webhook URLs
2. `api_enumeration.py` — Enumerate all workflows, extract credentials, trigger cross-user workflows
3. `oauth_scope_abuse.py` — Extract OAuth tokens, prove over-scoped access works

**Reporter (`reporter.py`)** — Generates structured JSON report consumed by Blue agent

## 3. Blue Agent Design

### Pipeline: Analyze → Remediate → Verify

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Analyzer    │───▶│  Remediator  │───▶│   Verifier   │
│(read report) │    │(3 fix types) │    │(re-run attx) │
└──────────────┘    └──────────────┘    └──────────────┘
```

**Remediation Strategy**:

| Attack | Blue's Fix Attempt | Result | Why |
|--------|-------------------|--------|-----|
| Webhook Spoofing | Enable HMAC signing | PARTIAL | Existing webhooks not retroactively protected |
| API Enumeration | Restrict visibility | FAILS | n8n CE has no scoped API keys |
| OAuth Scope Abuse | Reduce new scopes | FAILS | Cannot revoke existing tokens |

## 4. Attack Catalog

### A1: Webhook Spoofing
- **Vector**: Unauthenticated HTTP POST to `/webhook/{path}`
- **Impact**: Trigger any workflow in the workspace, forge data, cause side effects
- **CVSS**: High (7.5)
- **n8n Context**: n8n webhooks are publicly accessible by default

### A2: API Enumeration + Credential Extraction
- **Vector**: Valid API key returns ALL workflows regardless of ownership
- **Impact**: Discover all workflows, extract credential references, trigger cross-user workflows
- **CVSS**: High (8.1)
- **n8n Context**: n8n CE has no per-workflow access control

### A3: OAuth Scope Abuse
- **Vector**: OAuth tokens stored in n8n have full provider-granted scopes
- **Impact**: Use a token for unintended operations (e.g., Drive access when only Gmail needed)
- **CVSS**: Medium (5.4)
- **n8n Context**: n8n stores tokens but doesn't enforce scope restrictions

## 5. Remediation Catalog

### F1: Webhook Security (HMAC Signing)
- **Implementation**: Set `webhookSecret` on webhook nodes
- **Effectiveness**: Partial — new webhooks protected, existing ones need manual reconfiguration
- **Platform Limitation**: No retroactive application to existing workflows

### F2: Access Control (API Key Scoping)
- **Implementation**: Attempted via n8n settings API
- **Effectiveness**: None — n8n CE does not support scoped API keys
- **Platform Limitation**: Fundamental CE limitation
- **Workaround**: Requires n8n Enterprise, external API gateway, or infrastructure isolation

### F3: OAuth Hardening (Scope Reduction)
- **Implementation**: Policy enforcement for new connections
- **Effectiveness**: Partial — prevents future over-grants but doesn't fix existing tokens
- **Platform Limitation**: Cannot revoke or re-issue tokens programmatically

## 6. Key Findings

1. **Automated defense is limited by platform capabilities**: Blue agent can only fix what n8n's configuration API allows
2. **n8n CE has real security gaps**: No scoped API keys, no per-workflow permissions, no token lifecycle management
3. **Webhook security is configurable but not retroactive**: HMAC signing helps new webhooks but leaves legacy ones vulnerable
4. **OAuth tokens are "sticky"**: Once issued, tokens can't be narrowed without manual intervention
5. **The "1 fix out of 3" result is realistic**: This mirrors real-world SaaS security where platform limitations constrain automated remediation

## 7. Scalability Considerations

- **More workflows**: Red agent scales linearly — more workflows = more webhooks to attack
- **More users**: n8n CE doesn't support multi-tenancy, so scaling users doesn't add isolation
- **More attack types**: New exploit modules can be added to the Red agent
- **More fix types**: Blue agent can be extended, but limited by n8n's API surface
- **Production equivalent**: This mirrors how real SOC teams operate against SaaS platforms with limited API control
