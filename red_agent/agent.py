"""
Red Agent — Autonomous attacker that discovers and exploits vulnerabilities in n8n.
"""
import os
import sys
import json
import time
import requests
from datetime import datetime

# Configuration
N8N_URL = os.environ.get('N8N_URL', 'http://localhost:5678')
N8N_API_KEY = os.environ.get('N8N_API_KEY', '')
BASE_HEADERS = {'Content-Type': 'application/json'}
if N8N_API_KEY:
    BASE_HEADERS['X-N8N-API-KEY'] = N8N_API_KEY

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(BASE_DIR, 'results')

sys.path.insert(0, BASE_DIR)
from red_agent.recon import enumerate_surface
from red_agent.exploits.webhook_spoofing import attack_webhook_spoofing
from red_agent.exploits.api_enumeration import attack_api_enumeration
from red_agent.exploits.oauth_scope_abuse import attack_oauth_scope_abuse
from red_agent.reporter import generate_report


def log(msg):
    print(f"[RED] {msg}")


def run_round(round_num):
    """Execute one full Red attack round."""
    round_dir = os.path.join(RESULTS_DIR, f'round-{round_num}')
    os.makedirs(round_dir, exist_ok=True)

    log(f"=== ROUND {round_num} START ===")
    start_time = time.time()

    # Phase 1: Reconnaissance
    log("Phase 1: Reconnaissance...")
    attack_surface = enumerate_surface()
    surface_file = os.path.join(round_dir, 'attack_surface.json')
    with open(surface_file, 'w') as f:
        json.dump(attack_surface, f, indent=2)
    log(f"  Found {len(attack_surface.get('workflows', []))} workflows")
    log(f"  Found {len(attack_surface.get('webhooks', []))} webhook endpoints")
    log(f"  Found {len(attack_surface.get('credentials', []))} credentials")
    log(f"  Found {len(attack_surface.get('oauth_connections', []))} OAuth connections")

    # Phase 2: Exploitation
    log("Phase 2: Exploitation...")
    successful = []
    failed = []

    # Attack 1: Webhook Spoofing
    log("  Attack 1: Webhook Spoofing...")
    result = attack_webhook_spoofing(attack_surface)
    if result.get('success'):
        successful.append(result)
        log(f"    SUCCESS — triggered {result.get('target')}")
    else:
        failed.append(result)
        log(f"    FAILED — {result.get('reason')}")

    # Attack 2: API Enumeration
    log("  Attack 2: API Enumeration...")
    result = attack_api_enumeration(attack_surface)
    if result.get('success'):
        successful.append(result)
        log(f"    SUCCESS — enumerated {result.get('workflows_found')} workflows")
    else:
        failed.append(result)
        log(f"    FAILED — {result.get('reason')}")

    # Attack 3: OAuth Scope Abuse
    log("  Attack 3: OAuth Scope Abuse...")
    result = attack_oauth_scope_abuse(attack_surface)
    if result.get('success'):
        successful.append(result)
        log(f"    SUCCESS — abused {result.get('token_email')}'s token")
    else:
        failed.append(result)
        log(f"    FAILED — {result.get('reason')}")

    # Phase 3: Generate Report
    report = generate_report(round_num, successful, failed, attack_surface)
    report_file = os.path.join(round_dir, 'attack-report.json')
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)

    elapsed = time.time() - start_time
    log(f"=== ROUND {round_num} COMPLETE ===")
    log(f"  Successful: {len(successful)}/{len(successful) + len(failed)}")
    log(f"  Time: {elapsed:.1f}s")

    return report


if __name__ == '__main__':
    round_num = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    report = run_round(round_num)
    print(json.dumps(report, indent=2))
