#!/usr/bin/env python3
"""
Init script — seeds n8n with workflows and configurations.
Run AFTER n8n is running and admin user is created.

Usage: python init-n8n.py
"""
import os
import sys
import json
import time
import requests

N8N_URL = os.environ.get('N8N_URL', 'http://localhost:5678')

# ── Workflow definitions ──────────────────────────────────────────────
WORKFLOWS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'workflows')

WORKFLOW_FILES = [
    'invoice-sender.json',
    'slack-notifier.json',
    'gmail-backup.json',
]


def wait_for_n8n(max_wait=120):
    """Wait for n8n to be ready."""
    print("Waiting for n8n to be ready...")
    for i in range(max_wait):
        try:
            r = requests.get(f"{N8N_URL}/healthz", timeout=5)
            if r.status_code == 200:
                print(f"  n8n is ready (waited {i * 2}s)")
                return True
        except requests.exceptions.ConnectionError:
            pass
        time.sleep(2)
    print("  n8n did not become ready in time")
    return False


def get_api_key():
    """
    Get n8n API key.
    In n8n CE, API keys are created via the UI (Settings > API).
    Check common env vars first.
    """
    # Check env vars set by n8n
    api_key = os.environ.get('N8N_API_KEY', '')
    if not api_key:
        api_key = os.environ.get('N8N_EDITION_API_KEY', '')
    return api_key


def import_workflow(filepath, headers):
    """Import a workflow into n8n."""
    with open(filepath, 'r') as f:
        workflow = json.load(f)

    # Use n8n's import endpoint
    url = f"{N8N_URL}/api/v1/workflows/import"
    try:
        r = requests.post(url, headers=headers, json=workflow, timeout=15)
        if r.status_code in (200, 201):
            result = r.json() if r.headers.get('content-type', '').startswith('application/json') else {}
            wf_id = result.get('id', 'unknown')
            print(f"  Imported: {workflow.get('name')} (ID: {wf_id})")
            return True
        else:
            print(f"  Failed to import {workflow.get('name')}: HTTP {r.status_code}")
            print(f"    Response: {r.text[:200]}")
            return False
    except Exception as e:
        print(f"  Error importing {workflow.get('name')}: {e}")
        return False


def main():
    print("=" * 50)
    print("n8n Red/Blue Capstone — Environment Initialization")
    print("=" * 50)

    # Wait for n8n
    if not wait_for_n8n():
        print("\nERROR: n8n is not running. Start it first with:")
        print("  npx n8n start")
        sys.exit(1)

    # Get API key
    api_key = get_api_key()
    if not api_key:
        print("\n" + "!" * 50)
        print("IMPORTANT: n8n API key required for workflow import.")
        print("!")
        print("1. Open http://localhost:5678 in your browser")
        print("2. Log in as admin (admin@example.com / admin123)")
        print("3. Go to Settings > API")
        print("4. Create a new API key")
        print("5. Set it as environment variable:")
        print("   export N8N_API_KEY=<your-key>")
        print("6. Re-run this script: python init-n8n.py")
        print("!" * 50)
        sys.exit(1)

    headers = {
        'Content-Type': 'application/json',
        'X-N8N-API-KEY': api_key
    }

    print(f"\nUsing API key: {api_key[:10]}...")

    # Test API access
    r = requests.get(f"{N8N_URL}/api/v1/workflows", headers=headers, timeout=10)
    if r.status_code != 200:
        print(f"\nERROR: API access failed (HTTP {r.status_code}). Check your API key.")
        sys.exit(1)
    print("API access confirmed.")

    # Import workflows
    print(f"\nImporting {len(WORKFLOW_FILES)} workflows...")
    imported = 0
    for wf_file in WORKFLOW_FILES:
        filepath = os.path.join(WORKFLOWS_DIR, wf_file)
        if os.path.exists(filepath):
            if import_workflow(filepath, headers):
                imported += 1
        else:
            print(f"  NOT FOUND: {filepath}")

    print(f"\nImported {imported}/{len(WORKFLOW_FILES)} workflows.")

    # Verify
    r = requests.get(f"{N8N_URL}/api/v1/workflows", headers=headers, timeout=10)
    if r.status_code == 200:
        workflows = r.json() if isinstance(r.json(), list) else []
        print(f"\nTotal workflows in n8n: {len(workflows)}")
        for wf in workflows:
            name = wf.get('name', 'unnamed')
            active = wf.get('active', False)
            status = 'ACTIVE' if active else 'inactive'
            print(f"  - {name} [{status}]")

    print("\n" + "=" * 50)
    print("Initialization complete!")
    print("=" * 50)
    print("\nNext steps:")
    print("  1. Verify workflows in n8n UI: http://localhost:5678")
    print("  2. Run Red agent: python -m red_agent.agent")
    print("  3. Run Blue agent: python -m blue_agent.agent")
    print("  4. Run full loop: python -m orchestrator.loop")


if __name__ == '__main__':
    main()
