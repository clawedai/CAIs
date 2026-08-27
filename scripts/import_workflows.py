"""Import n8n workflows via API."""
import json
import requests
import os

API_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI4MGE4ZDg0OC0xZWIwLTRmZDUtYTI0My1hZjdiNDA5ZGM0MzAiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiMzc3ODc0NTAtMGUzYi00YTJlLThmMjUtNTY1ZDQxMTg0MDA1IiwiaWF0IjoxNzg3NTUxNDM3LCJleHAiOjE3OTAxMzYwMDB9.G1_bHZppwJD49aC4ACutSxfE0f-UnUVjuXP4m3RClUQ"
BASE = "http://localhost:5678/api/v1"
HEADERS = {
    "Content-Type": "application/json",
    "X-N8N-API-KEY": API_KEY
}

WF_DIR = r"D:\d8tice\Capstone project work\n8n-red-blue-capstone\n8n-config\init-data\workflows"


def load_workflow(filename):
    """Load workflow JSON, skipping // comment lines."""
    path = os.path.join(WF_DIR, filename)
    lines = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if not stripped.startswith("//"):
                lines.append(line)
    return json.loads("".join(lines))


def import_workflow(filename):
    wf = load_workflow(filename)
    payload = {
        "name": wf.get("name", filename),
        "nodes": wf.get("nodes", []),
        "connections": wf.get("connections", {}),
        "settings": {}
    }
    resp = requests.post(
        f"{BASE}/workflows",
        headers=HEADERS,
        json=payload,
        timeout=30
    )
    print(f"{filename}: {resp.status_code}")
    if resp.status_code in (200, 201):
        result = resp.json()
        wf_id = result.get('id', result.get('data', {}).get('id', '?'))
        print(f"  -> Imported as workflow ID: {wf_id}")
        return wf_id
    else:
        print(f"  -> Error: {resp.text[:500]}")
        return None


if __name__ == "__main__":
    files = ["gmail-backup.json", "invoice-sender.json", "slack-notifier.json"]
    for f in files:
        import_workflow(f)
        print()
