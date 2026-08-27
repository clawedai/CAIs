"""
Blue Agent — Attempts to remediate Red's attacks using only n8n's native configuration.
"""
import os
import sys
import json
import time
import requests

N8N_URL = os.environ.get('N8N_URL', 'http://localhost:5678')
N8N_API_KEY = os.environ.get('N8N_API_KEY', '')

HEADERS = {'Content-Type': 'application/json'}
if N8N_API_KEY:
    HEADERS['X-N8N-API-KEY'] = N8N_API_KEY

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(BASE_DIR, 'results')

sys.path.insert(0, BASE_DIR)
from blue_agent.remediator import remediate_attacks
from blue_agent.verifier import verify_fixes


def log(msg):
    print(f"[BLUE] {msg}")


def run_round(round_num):
    """Execute one full Blue defense round."""
    round_dir = os.path.join(RESULTS_DIR, f'round-{round_num}')
    attack_report_file = os.path.join(round_dir, 'attack-report.json')

    if not os.path.exists(attack_report_file):
        log(f"No attack report found at {attack_report_file}. Run Red agent first.")
        return None

    with open(attack_report_file, 'r') as f:
        attack_report = json.load(f)

    log(f"=== BLUE ROUND {round_num} START ===")
    log(f"Processing {len(attack_report.get('successful_attacks', []))} successful attacks...")
    start_time = time.time()

    # Phase 1: Remediation
    fix_report = remediate_attacks(attack_report)
    fix_file = os.path.join(round_dir, 'fix-report.json')
    with open(fix_file, 'w') as f:
        json.dump(fix_report, f, indent=2)
    log(f"Fix report written to {fix_file}")

    # Phase 2: Verification
    verification_report = verify_fixes(fix_report, attack_report)
    verify_file = os.path.join(round_dir, 'verification-report.json')
    with open(verify_file, 'w') as f:
        json.dump(verification_report, f, indent=2)
    log(f"Verification report written to {verify_file}")

    elapsed = time.time() - start_time
    log(f"=== BLUE ROUND {round_num} COMPLETE ===")
    log(f"  Attacks fully fixed: {sum(1 for v in verification_report.get('verifications', []) if v.get('status') == 'fixed')}")
    log(f"  Attacks partially fixed: {sum(1 for v in verification_report.get('verifications', []) if v.get('status') == 'partial')}")
    log(f"  Attacks unfixable: {sum(1 for v in verification_report.get('verifications', []) if v.get('status') == 'unfixable')}")
    log(f"  Time: {elapsed:.1f}s")

    return verification_report


if __name__ == '__main__':
    round_num = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    result = run_round(round_num)
    if result:
        print(json.dumps(result, indent=2))
