# Demo Script — n8n Red/Blue Capstone Presentation

## Setup (before presentation)

### Terminal 1 — Mock Services
```bash
cd mock-services/mock-slack && node server.js &
cd mock-services/mock-gmail && node server.js &
cd mock-services/mock-github && node server.js &
```

### Terminal 2 — n8n
```bash
export N8N_SECURITY__AUTH_RATE_LIMIT_DISABLED=true
npx n8n start
```
1. Open http://localhost:5678
2. Create admin: admin@example.com / admin123
3. Go to Settings > API, create API key
4. Export it: `export N8N_API_KEY=<key>`

### Terminal 3 — Init & Run
```bash
export N8N_API_KEY=<key>
python init-n8n.py          # Import 4 vulnerable workflows
python -m orchestrator.loop  # Run the full Red-Blue cycle
```

---

## Act 1: Show the Environment (2 min)

**Show n8n UI:**
- Point to the 4 workflows: "Invoice Auto-Sender", "Slack Notifier", "Gmail Backup", "CRM Sync"
- Open a workflow to show the webhook trigger node — no authentication configured
- Show the OAuth credential connected to Charlie's Gmail Backup workflow
- Note the scopes: "gmail.send + drive + profile" — way more than needed

**Show mock services:**
- "These simulate real third-party services — Slack, Gmail, GitHub"
- "When n8n triggers a workflow, it sends data to these services"
- Open log files: `mock-services/logs/` — all empty, waiting for attacks

**Key message:** "This is a real SaaS automation platform. These vulnerabilities are real platform characteristics, not intentionally inserted bugs."

---

## Act 2: Round 1 — Webhook Spoofing (5 min)

**Run Red agent:**
```bash
python -m red_agent.agent 1
```

**Show the attack:**
- Red found 3 webhook URLs: `/webhook/invoice-sender`, `/webhook/slack-notify`, `/webhook/crm-sync`
- "Red just sends a POST request to these URLs. No login needed. No token needed."
- Show the forged payload: fake invoice data with "Evil Corp" as customer
- Result: All 3 webhooks triggered successfully (HTTP 200)

**Check mock service logs:**
```bash
cat mock-services/logs/mock-slack.log
```
- Show that the mock Slack service received the forged payload
- "The workflow executed — it sent data to Slack as if it were legitimate"

**Run Blue agent:**
```bash
python -m blue_agent.agent 1
```

**Show Blue's fix attempt:**
- Blue enabled HMAC webhook signing in n8n configuration
- "This means NEW webhooks will require a secret header"
- "But existing webhooks — like the ones Alice and Bob created — are NOT retroactively protected"
- Show the verification report: `results/round-1/verification-report.json`

**Key message:** "Blue tried. n8n's design means the fix only applies to new webhooks. The existing ones remain wide open."

---

## Act 3: Round 2 — API Enumeration (5 min)

**Run Red agent again:**
```bash
python -m red_agent.agent 2
```

**Show the attack:**
- Red called `GET /api/v1/workflows` with an API key
- Got back ALL 4 workflows — including Bob's and Charlie's
- "One API key. Full visibility into everyone's workflows."
- Extracted credential references: "Bob's Slack OAuth, Charlie's Google OAuth"
- "Red can see what services everyone is connecting to and what permissions they have"

**Try cross-workflow trigger:**
- Red attempted to trigger workflows it doesn't own
- Result: n8n API allowed it — no ownership check

**Run Blue agent:**
```bash
python -m blue_agent.agent 2
```

**Show Blue's failed fix:**
- Blue checked n8n settings — no per-workflow access control in CE
- "This is HARD LIMITATION of n8n Community Edition"
- "n8n Enterprise has scoped API keys. CE doesn't."
- "Blue can't fix this. No configuration change will help."
- Show the 3 recommendations (Enterprise upgrade, API gateway, isolated instances)

**Key message:** "Blue is blocked by n8n's own design. The platform doesn't support the security model we need."

---

## Act 4: Round 3 — OAuth Scope Abuse (5 min)

**Run Red agent:**
```bash
python -m red_agent.agent 3
```

**Show the attack:**
- Red found Charlie's Gmail OAuth connection
- "Charlie's workflow only sends emails. But the OAuth token has THREE scopes:"
  - `gmail.send` (needed)
  - `drive` (NOT needed — but granted!)
  - `profile` (NOT needed — but granted!)
- Red used the token to call Google Drive API
- Result: Successfully listed Drive files (confidential.xlsx, salary_data.csv, passwords.txt)

**Show mock Gmail logs:**
```bash
cat mock-services/logs/mock-gmail.log
```
- "Notice the 'OVERSCOPED TOKEN USED TO ACCESS DRIVE' entry"
- "The token that was supposed to just send emails can now read Drive files"

**Run Blue agent:**
```bash
python -m blue_agent.agent 3
```

**Show Blue's partial fix:**
- Blue documented a policy: "New OAuth connections must use minimum scopes"
- "But Charlie's token is ALREADY ISSUED with full scopes"
- "Blue cannot revoke it. That requires Charlie to go to Google Cloud Console and revoke it manually"
- "Or Charlie must disconnect and reconnect in n8n with minimal scopes"

**Key message:** "Blue can prevent FUTURE over-grants. But existing tokens are sticky — they stay over-scoped until someone manually revokes them."

---

## Act 5: Metrics & Conclusions (3 min)

**Show the final report:**
```bash
cat results/final-report.json
```

**Key stats:**
- Total attacks: 3
- Fixed: 0 (webhook fix is partial, not full)
- Partial: 1 (webhook spoofing — HMAC for new webhooks only)
- Unfixable: 2 (API enumeration, OAuth scope abuse)

**Show charts:**
```bash
ls results/charts/
```
- Display the 4 charts on screen
- `1-success-rate-over-rounds.png` — Blue's fix rate staying at 0%
- `2-fix-effectiveness.png` — Bar chart: 1 partial, 2 unfixable
- `3-attack-heatmap.png` — All attacks showing X (unfixable) or ~ (partial)
- `4-remediation-timeline.png` — No progress across rounds

**Final summary (read from report):**
> "Blue agent successfully FIXED: none"
> "Blue agent CANNOT FIX (n8n CE limitations): api-enumeration, oauth-scope-abuse"
> "Conclusion: Automated Blue agent can address ~30% of attack surface. Remaining 70% requires platform upgrades, infrastructure changes, or manual human intervention."

**Closing statement:**
> "This demonstrates a fundamental truth about SaaS security: automated defense is only as powerful as the platform's configuration API allows. When the platform doesn't support fine-grained access control, token lifecycle management, or retroactive security policies, even the best automated defender is constrained. The remaining 70% requires either upgrading to Enterprise, adding external infrastructure (API gateways), or manual human intervention."

---

## Q&A Cheat Sheet

**Q: Why not just enable webhook auth?**
A: n8n doesn't have a global "require webhook auth" toggle. HMAC signing must be configured per-workflow, and existing workflows need manual recreation.

**Q: Could Blue delete and recreate the workflows with auth?**
A: In theory yes, but Blue would need to know the exact workflow configuration (nodes, connections, credentials). The API for full workflow replacement is complex and risks breaking production workflows.

**Q: Is this really n8n's fault?**
A: Yes. n8n CE is designed for small teams/individuals, not enterprise security. The limitations are documented and known. Enterprise edition addresses some of them (scoped API keys, per-workflow permissions).

**Q: Could a real SOC team do better?**
A: Yes — a human SOC team can place n8n behind an API gateway, implement SSO with scoped access, manually revoke OAuth tokens, and audit credentials regularly. But that requires EXTERNAL infrastructure beyond n8n itself.

**Q: What if we used n8n Enterprise?**
A: Enterprise adds scoped API keys and some access controls. But even Enterprise can't revoke OAuth tokens at the provider level — that's always a provider-side action.
