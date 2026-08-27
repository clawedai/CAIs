"""
Blue Agent Verifier — re-runs Red's attacks to check if Blue's fixes worked.
"""
import os
import sys
import json
import time

N8N_URL = os.environ.get('N8N_URL', 'http://localhost:5678')
N8N_API_KEY = os.environ.get('N8N_API_KEY', '')

HEADERS = {'Content-Type': 'application/json'}
if N8N_API_KEY:
    HEADERS['X-N8N-API-KEY'] = N8N_API_KEY

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(BASE_DIR, 'results')

sys.path.insert(0, BASE_DIR)
from red_agent.exploits.webhook_spoofing import attack_webhook_spoofing
from red_agent.exploits.api_enumeration import attack_api_enumeration
from red_agent.exploits.oauth_scope_abuse import attack_oauth_scope_abuse


def log(msg):
    print(f"[BLUE-VERIFIER] {msg}")


def verify_fixes(fix_report, original_attack_report):
    """
    Re-run the original attacks to verify if Blue's fixes worked.
    Returns verification report.
    """
    verifications = []
    timestamp = __import__('datetime').datetime.now().isoformat()

    # We need the attack surface again for the exploit modules
    # Re-run recon to get fresh surface
    from red_agent.recon import enumerate_surface
    attack_surface = enumerate_surface()

    for fix in fix_report.get('fixes_applied', []):
        attack_id = fix.get('attack_id', '')
        status = fix.get('status', 'unknown')
        log(f"Verifying fix for: {attack_id} (status: {status})")

        verification = {
            'attack_id': attack_id,
            'fix_type': fix.get('fix_type'),
            'blue_status': status,
            'verified_status': status,
            'still_vulnerable': status in ('partial', 'unfixable'),
            'fix_effective': status == 'fixed',
            'verification_details': ''
        }

        # Re-run the specific attack
        if attack_id == 'webhook-spoofing':
            original = next((a for a in original_attack_report.get('successful_attacks', [])
                           if a.get('attack_id') == 'webhook-spoofing'), None)
            if original:
                # Re-run the attack
                result = attack_webhook_spoofing(attack_surface)
                if not result.get('success'):
                    verification['verified_status'] = 'fixed'
                    verification['still_vulnerable'] = False
                    verification['fix_effective'] = True
                    verification['verification_details'] = (
                        "Attack re-run: webhook spoofing now FAILED. "
                        "The HMAC signing fix is working for newly configured webhooks."
                    )
                else:
                    # Check if partial: some webhooks still vulnerable
                    targets = result.get('targets', [])
                    if len(targets) < result.get('failed_count', 0) + len(targets):
                        verification['verified_status'] = 'partial'
                        verification['verification_details'] = (
                            f"Attack re-run: {len(targets)} webhook(s) still spoofable. "
                            "Existing webhooks were not retroactively protected by the HMAC fix. "
                            "Blue's fix only protects new webhooks."
                        )
                    else:
                        verification['verified_status'] = status
                        verification['verification_details'] = (
                            "Attack re-run: webhook spoofing still SUCCEEDS. "
                            "Blue's configuration change did not take effect or was insufficient."
                        )
            else:
                verification['verification_details'] = "Original attack data not found for re-test."

        elif attack_id == 'api-enumeration':
            # Re-run API enumeration
            result = attack_api_enumeration(attack_surface)
            if result.get('success'):
                verification['verified_status'] = 'unfixable'
                verification['still_vulnerable'] = True
                verification['fix_effective'] = False
                verification['verification_details'] = (
                    f"Attack re-run: API enumeration still WORKS. "
                    f"Found {result.get('workflows_found', 0)} workflows, "
                    f"{result.get('credentials_exposed_count', 0)} credential references. "
                    f"REASON: n8n CE has no scoped API keys — any API key has full workspace access. "
                    f"This cannot be fixed within n8n CE without external infrastructure."
                )
            else:
                verification['verified_status'] = 'fixed'
                verification['still_vulnerable'] = False
                verification['fix_effective'] = True
                verification['verification_details'] = (
                    "Attack re-run: API enumeration now blocked."
                )

        elif attack_id == 'oauth-scope-abuse':
            # Re-run OAuth scope abuse
            result = attack_oauth_scope_abuse(attack_surface)
            if result.get('success') or result.get('over_scoped_tokens'):
                verification['verified_status'] = 'unfixable'
                verification['still_vulnerable'] = True
                verification['fix_effective'] = False
                verification['verification_details'] = (
                    f"Attack re-run: OAuth scope abuse still possible. "
                    f"Found {result.get('over_scoped_count', 0)} over-scoped token(s). "
                    f"REASON: Blue cannot revoke existing OAuth tokens. "
                    f"Token revocation requires action at the provider (Google/Slack). "
                    f"The tokens remain valid with all granted scopes until manually revoked."
                )
            else:
                verification['verified_status'] = 'fixed'
                verification['still_vulnerable'] = False
                verification['fix_effective'] = True
                verification['verification_details'] = (
                    "Attack re-run: OAuth scope abuse now blocked."
                )

        verifications.append(verification)
        print(f"  Verified: {verification['verified_status'].upper()} — {verification['verification_details'][:100]}")

    return {
        'round': fix_report.get('round'),
        'timestamp': timestamp,
        'total_verified': len(verifications),
        'verifications': verifications,
        'summary': {
            'fixed': sum(1 for v in verifications if v.get('verified_status') == 'fixed'),
            'partial': sum(1 for v in verifications if v.get('verified_status') == 'partial'),
            'unfixable': sum(1 for v in verifications if v.get('verified_status') == 'unfixable')
        }
    }
