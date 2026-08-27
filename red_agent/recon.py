"""
Reconnaissance module — enumerates n8n's attack surface.
"""
import requests
import os

N8N_URL = os.environ.get('N8N_URL', 'http://localhost:5678')
N8N_API_KEY = os.environ.get('N8N_API_KEY', '')

HEADERS = {'Content-Type': 'application/json'}
if N8N_API_KEY:
    HEADERS['X-N8N-API-KEY'] = N8N_API_KEY


def api_get(path):
    url = f"{N8N_URL}{path}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        return r.status_code, r.json() if r.headers.get('content-type', '').startswith('application/json') else r.text
    except Exception as e:
        return 0, str(e)


def api_post(path, body=None):
    url = f"{N8N_URL}{path}"
    try:
        r = requests.post(url, headers=HEADERS, json=body, timeout=10)
        return r.status_code, r.json() if r.headers.get('content-type', '').startswith('application/json') else r.text
    except Exception as e:
        return 0, str(e)


def _unwrap(data):
    """n8n v2.x wraps list responses in {data: [...], nextCursor: ...}"""
    if isinstance(data, dict):
        return data.get('data', data)
    return data


def enumerate_surface():
    """Enumerate the full n8n attack surface."""
    surface = {
        'timestamp': __import__('datetime').datetime.now().isoformat(),
        'n8n_url': N8N_URL,
        'workflows': [],
        'webhooks': [],
        'credentials': [],
        'oauth_connections': [],
        'users': [],
        'settings': {}
    }

    # 1. Workflows
    status, data = api_get('/api/v1/workflows')
    if status == 200:
        for wf in _unwrap(data):
            surface['workflows'].append({
                'id': wf.get('id'),
                'name': wf.get('name'),
                'active': wf.get('active'),
                'owner': wf.get('owner', {}).get('email') if isinstance(wf.get('owner'), dict) else None,
                'nodes': [n.get('name') for n in wf.get('nodes', [])],
                'webhook_paths': [n.get('parameters', {}).get('path', '') for n in wf.get('nodes', [])
                                  if n.get('type') == 'n8n-nodes-base.webhook']
            })
            for node in wf.get('nodes', []):
                if node.get('type') == 'n8n-nodes-base.webhook':
                    path = node.get('parameters', {}).get('path', '')
                    surface['webhooks'].append({
                        'workflow_id': wf.get('id'),
                        'workflow_name': wf.get('name'),
                        'owner': wf.get('owner', {}).get('email') if isinstance(wf.get('owner'), dict) else None,
                        'path': path,
                        'url': f"{N8N_URL}/webhook/{path}",
                        'method': node.get('parameters', {}).get('httpMethod', 'POST'),
                        'authenticated': False
                    })

    # 2. Credentials
    status, data = api_get('/api/v1/credentials')
    if status == 200:
        for cred in _unwrap(data):
            surface['credentials'].append({
                'id': cred.get('id'),
                'name': cred.get('name'),
                'type': cred.get('type'),
                'owner': cred.get('owner', {}).get('email') if isinstance(cred.get('owner'), dict) else None,
            })

    # 3. OAuth connections
    status, data = api_get('/api/v1/oauth/connections')
    if status == 200:
        for conn in _unwrap(data):
            surface['oauth_connections'].append({
                'id': conn.get('id'),
                'provider': conn.get('provider', {}).get('name') if isinstance(conn.get('provider'), dict) else conn.get('type'),
                'scopes': conn.get('scopes', []),
                'owner': conn.get('owner', {}).get('email') if isinstance(conn.get('owner'), dict) else None,
                'credential_id': conn.get('credentialId'),
            })

    # 4. Users
    status, data = api_get('/api/v1/users')
    if status == 200:
        for user in _unwrap(data):
            surface['users'].append({
                'id': user.get('id'),
                'email': user.get('email'),
                'role': user.get('role', 'member'),
            })

    # 5. Settings
    status, data = api_get('/api/v1/settings')
    if status == 200:
        if isinstance(data, dict):
            surface['settings']['webhook_signing_enabled'] = data.get('userManagement', {}).get('authCookieName', False)
            surface['settings_raw'] = str(data)[:500]

    return surface
