"""
Demo Dashboard — Serves a rich HTML dashboard showing Red/Blue results.
Run: python dashboard.py
"""
import json
import os
import sys
from flask import Flask, render_template_string, jsonify

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, 'results')

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Red/Blue Security Demo — Dashboard</title>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0a0e17; color: #e0e6ed; min-height: 100vh; }
.header { background: linear-gradient(135deg, #1a1f35 0%, #0d1117 100%); border-bottom: 2px solid #30363d; padding: 24px 32px; }
.header h1 { font-size: 1.6em; color: #58a6ff; margin-bottom: 4px; }
.header p { color: #8b949e; font-size: 0.9em; }
.container { max-width: 1400px; margin: 0 auto; padding: 24px; }

/* KPI Cards */
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 32px; }
.kpi-card { background: #161b22; border: 1px solid #30363d; border-radius: 12px; padding: 20px; text-align: center; transition: transform 0.2s; }
.kpi-card:hover { transform: translateY(-2px); }
.kpi-value { font-size: 2.4em; font-weight: 700; margin-bottom: 4px; }
.kpi-value.red { color: #f85149; }
.kpi-value.blue { color: #3fb950; }
.kpi-value.yellow { color: #d29922; }
.kpi-value.blue-info { color: #58a6ff; }
.kpi-label { color: #8b949e; font-size: 0.85em; text-transform: uppercase; letter-spacing: 0.5px; }

/* Section */
.section { background: #161b22; border: 1px solid #30363d; border-radius: 12px; margin-bottom: 24px; overflow: hidden; }
.section-header { background: #1c2129; padding: 16px 20px; border-bottom: 1px solid #30363d; font-size: 1.1em; font-weight: 600; color: #58a6ff; display: flex; align-items: center; gap: 8px; }
.section-body { padding: 20px; }

/* Round cards */
.round-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 16px; }
.round-card { background: #0d1117; border: 1px solid #30363d; border-radius: 8px; padding: 16px; }
.round-title { font-weight: 600; color: #8b949e; margin-bottom: 12px; font-size: 0.9em; text-transform: uppercase; }
.attack-item { display: flex; align-items: center; gap: 10px; padding: 8px 0; border-bottom: 1px solid #21262d; }
.attack-item:last-child { border-bottom: none; }
.badge { padding: 3px 10px; border-radius: 12px; font-size: 0.75em; font-weight: 600; text-transform: uppercase; }
.badge-success { background: #23863633; color: #3fb950; }
.badge-danger { background: #da363333; color: #f85149; }
.badge-warn { background: #d2992233; color: #d29922; }
.badge-muted { background: #484f5833; color: #8b949e; }
.attack-name { flex: 1; font-size: 0.9em; }

/* Findings table */
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th { background: #1c2129; color: #8b949e; font-size: 0.8em; text-transform: uppercase; padding: 10px 14px; text-align: left; border-bottom: 1px solid #30363d; }
td { padding: 10px 14px; border-bottom: 1px solid #21262d; font-size: 0.9em; }
tr:last-child td { border-bottom: none; }
tr:hover td { background: #1c2129; }

/* Progress bar */
.progress-bar { height: 8px; background: #21262d; border-radius: 4px; overflow: hidden; }
.progress-fill { height: 100%; border-radius: 4px; transition: width 0.5s ease; }

/* Heatmap */
.heatmap { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; }
.heat-cell { padding: 12px; border-radius: 8px; text-align: center; border: 1px solid #30363d; }
.heat-cell.vuln { background: #da363322; border-color: #f8514955; }
.heat-cell.fixed { background: #23863622; border-color: #3fb95055; }
.heat-cell.unfixable { background: #d2992222; border-color: #d2992255; }
.heat-cell .severity { font-size: 0.75em; color: #8b949e; text-transform: uppercase; }
.heat-cell .status { font-size: 1.1em; font-weight: 600; margin-top: 4px; }

/* Timeline */
.timeline { position: relative; padding-left: 24px; }
.timeline::before { content: ''; position: absolute; left: 8px; top: 0; bottom: 0; width: 2px; background: #30363d; }
.timeline-item { position: relative; padding-bottom: 16px; }
.timeline-item::before { content: ''; position: absolute; left: -20px; top: 4px; width: 10px; height: 10px; border-radius: 50%; background: #58a6ff; border: 2px solid #0a0e17; }

/* Findings box */
.finding { background: #0d1117; border-left: 3px solid #58a6ff; padding: 12px 16px; margin-bottom: 8px; border-radius: 0 6px 6px 0; }
.finding.vuln { border-left-color: #f85149; }
.finding.fix { border-left-color: #3fb950; }
.finding-title { font-weight: 600; margin-bottom: 4px; font-size: 0.9em; }
.finding-detail { color: #8b949e; font-size: 0.85em; line-height: 1.5; }

/* Terminal style */
.terminal { background: #0d1117; border: 1px solid #30363d; border-radius: 8px; padding: 16px; font-family: 'Fira Code', 'Cascadia Code', monospace; font-size: 0.85em; line-height: 1.6; max-height: 400px; overflow-y: auto; }
.terminal .log-red { color: #f85149; }
.terminal .log-blue { color: #3fb950; }
.terminal .log-yellow { color: #d29922; }
.terminal .log-info { color: #58a6ff; }
.terminal .log-gray { color: #484f58; }

/* Footer */
.footer { text-align: center; padding: 24px; color: #484f58; font-size: 0.8em; }

@media (max-width: 768px) {
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
  .round-grid { grid-template-columns: 1fr; }
}
</style>
</head>
<body>

<div class="header">
  <h1>🛡️ Red/Blue Security Demo — Live Dashboard</h1>
  <p>Autonomous adversarial security loop on n8n workflows &middot; Generated: {{ timestamp }}</p>
</div>

<div class="container">

  <!-- KPI Overview -->
  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-value blue-info">{{ metrics.total_rounds }}</div>
      <div class="kpi-label">Rounds Executed</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-value red">{{ metrics.total_attacks_attempted }}</div>
      <div class="kpi-label">Total Attacks</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-value blue">{{ metrics.total_attacks_fixed }}</div>
      <div class="kpi-label">Fully Fixed</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-value yellow">{{ metrics.total_attacks_unfixable }}</div>
      <div class="kpi-label">Unfixable (CE Limits)</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-value red" style="font-size:1.6em">{{ metrics.fix_rate }}%</div>
      <div class="kpi-label">Fix Rate</div>
    </div>
  </div>

  <!-- Progress -->
  <div class="section">
    <div class="section-header">📊 Fix Progress</div>
    <div class="section-body">
      <div class="progress-bar">
        <div class="progress-fill" style="width:{{ metrics.fix_rate }}%; background: linear-gradient(90deg, #f85149, #d29922, #3fb950);"></div>
      </div>
      <p style="margin-top:8px; color:#8b949e; font-size:0.85em;">
        {{ metrics.total_attacks_fixed }} of {{ metrics.total_attacks_attempted }} attacks remediated ({{ metrics.fix_rate }}%)
      </p>
    </div>
  </div>

  <!-- Attack Heatmap -->
  <div class="section">
    <div class="section-header">🔥 Vulnerability Heatmap</div>
    <div class="section-body">
      <div class="heatmap">
        {% for v in verifications %}
        <div class="heat-cell {{ v.verified_status }}">
          <div class="severity">{{ v.attack_id }}</div>
          <div class="status">
            {% if v.verified_status == 'fixed' %}✅ Fixed{% elif v.verified_status == 'partial' %}⚠️ Partial{% else %}🔒 Unfixable{% endif %}
          </div>
        </div>
        {% endfor %}
      </div>
    </div>
  </div>

  <!-- Round Details -->
  <div class="section">
    <div class="section-header">📋 Round-by-Round Breakdown</div>
    <div class="section-body">
      <div class="round-grid">
        {% for r in rounds %}
        <div class="round-card">
          <div class="round-title">Round {{ r.round }} — {{ r.timestamp[:19] }}</div>
          <div style="margin-bottom:8px; font-size:0.85em; color:#8b949e;">
            Attacks: {{ r.attacks_attempted }} &nbsp;|&nbsp;
            Fixed: {{ r.attacks_fixed }} &nbsp;|&nbsp;
            Unfixable: {{ r.attacks_unfixable }}
          </div>
          {% for v in r.verifications %}
          <div class="attack-item">
            <span class="badge {% if v.verified_status == 'fixed' %}badge-success{% elif v.verified_status == 'partial' %}badge-warn{% else %}badge-danger{% endif %}">
              {{ v.verified_status }}
            </span>
            <span class="attack-name">{{ v.attack_id }}</span>
          </div>
          {% endfor %}
        </div>
        {% endfor %}
      </div>
    </div>
  </div>

  <!-- Remediation Timeline -->
  <div class="section">
    <div class="section-header">🔧 Remediation Timeline</div>
    <div class="section-body">
      <div class="timeline">
        {% for f in timeline %}
        <div class="timeline-item">
          <div class="finding {{ 'fix' if f.fix_effective else 'vuln' }}">
            <div class="finding-title">{{ f.attack_id }} — {{ f.fix_type }}</div>
            <div class="finding-detail">{{ f.verification_details }}</div>
          </div>
        </div>
        {% endfor %}
      </div>
    </div>
  </div>

  <!-- Key Findings -->
  <div class="section">
    <div class="section-header">💡 Key Findings</div>
    <div class="section-body">
      {% for finding in findings %}
      <div class="finding vuln">
        <div class="finding-title">{{ finding }}</div>
      </div>
      {% endfor %}
    </div>
  </div>

  <!-- Terminal Output -->
  <div class="section">
    <div class="section-header">💻 Execution Log</div>
    <div class="section-body">
      <div class="terminal">{{ terminal }}</div>
    </div>
  </div>

</div>

<div class="footer">
  Red/Blue Security Demo &middot; Built with n8n {{ n8n_version }} &middot; {{ timestamp }}
</div>

</body>
</html>
"""


def load_results():
    """Load all result files."""
    data = {
        'final_report': None,
        'rounds': [],
        'verifications': [],
        'terminal_log': ''
    }

    final_path = os.path.join(RESULTS_DIR, 'final-report.json')
    if os.path.exists(final_path):
        with open(final_path) as f:
            data['final_report'] = json.load(f)

    for i in range(1, 10):
        fix_path = os.path.join(RESULTS_DIR, f'round-{i}', 'fix-report.json')
        verify_path = os.path.join(RESULTS_DIR, f'round-{i}', 'verification-report.json')
        if os.path.exists(fix_path):
            with open(fix_path) as f:
                data['rounds'].append(json.load(f))

    return data


def build_metrics(data):
    """Build dashboard metrics from result data."""
    report = data.get('final_report', {})
    fs = report.get('final_summary', {})

    return {
        'total_rounds': report.get('total_rounds', 0),
        'total_attacks_attempted': fs.get('total_attacks_attempted', 0),
        'total_attacks_fixed': fs.get('total_attacks_fixed', 0),
        'total_attacks_partial': fs.get('total_attacks_partial', 0),
        'total_attacks_unfixable': fs.get('total_attacks_unfixable', 0),
        'fix_rate': round(fs.get('total_attacks_fixed', 0) / max(fs.get('total_attacks_attempted', 1), 1) * 100, 1),
        'converged': report.get('converged', False),
    }


def build_terminal_log():
    """Build colored terminal log from all round results."""
    lines = []
    lines.append('<span class="log-info">[SYSTEM]</span> <span class="log-gray">Red/Blue Security Demo Dashboard loaded</span>')
    lines.append('<span class="log-gray">────────────────────────────────────────</span>')

    for i in range(1, 10):
        attack_path = os.path.join(RESULTS_DIR, f'round-{i}', 'attack-report.json')
        fix_path = os.path.join(RESULTS_DIR, f'round-{i}', 'fix-report.json')
        verify_path = os.path.join(RESULTS_DIR, f'round-{i}', 'verification-report.json')

        if not os.path.exists(attack_path):
            break

        with open(attack_path) as f:
            attack = json.load(f)
        with open(fix_path) as f:
            fix = json.load(f)

        lines.append(f'<span class="log-info">[ORCHESTRATOR]</span> <span class="log-yellow">─── ROUND {i} ───</span>')
        summary = attack.get('summary', {})
        lines.append(f'<span class="log-red">[RED]</span> Attacks: {summary.get("total_attacks", 0)} | Success: {summary.get("successful", 0)} | Failed: {summary.get("failed", 0)}')

        for a in attack.get('successful_attacks', []):
            lines.append(f'<span class="log-red">[RED]</span>   ✅ {a["attack_id"]}: {a.get("description", "")[:80]}')
        for a in attack.get('failed_attacks', []):
            lines.append(f'<span class="log-red">[RED]</span>   ❌ {a["attack_id"]}: {a.get("reason", "")[:80]}')

        fix_summary = fix.get('summary', {})
        lines.append(f'<span class="log-blue">[BLUE]</span> Fixed: {fix_summary.get("fixed", 0)} | Partial: {fix_summary.get("partial", 0)} | Unfixable: {fix_summary.get("unfixable", 0)}')

        if os.path.exists(verify_path):
            with open(verify_path) as f:
                verify = json.load(f)
            v_summary = verify.get('summary', {})
            lines.append(f'<span class="log-blue">[BLUE-VERIFIER]</span> Verified Fixed: {v_summary.get("fixed", 0)} | Still Vuln: {v_summary.get("unfixable", 0)}')

        lines.append('<span class="log-gray">────────────────────────────────────────</span>')

    lines.append('<span class="log-info">[ORCHESTRATOR]</span> <span class="log-blue">LOOP COMPLETE</span>')
    return '\n'.join(lines)


@app.route('/')
def dashboard():
    data = load_results()
    metrics = build_metrics(data)

    # Build verifications list (deduplicated by attack_id, latest wins)
    seen = {}
    for r in data['rounds']:
        for v in r.get('fixes_applied', []):
            seen[v.get('attack_id', '')] = v

    verifications = list(seen.values())

    # Build timeline from all fix reports
    timeline = []
    for r in data['rounds']:
        for f in r.get('fixes_applied', []):
            f['round'] = r.get('round', '?')
            timeline.append(f)

    # Key findings
    report = data.get('final_report', {})
    findings = report.get('final_summary', {}).get('key_findings', [
        'No final report available. Run the orchestrator loop first.'
    ])

    # Terminal log
    terminal = build_terminal_log()

    # N8N version
    n8n_ver = 'unknown'
    try:
        import requests
        r = requests.get('http://localhost:5678/healthz', timeout=5)
        n8n_ver = '2.x'
    except:
        pass

    timestamp = __import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    return render_template_string(
        DASHBOARD_HTML,
        metrics=metrics,
        verifications=verifications,
        rounds=data['rounds'],
        timeline=timeline,
        findings=findings,
        terminal=terminal,
        n8n_version=n8n_ver,
        timestamp=timestamp
    )


@app.route('/api/results')
def api_results():
    return jsonify(load_results())


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    print("Red/Blue Security Demo Dashboard")
    print(f"   Results dir: {RESULTS_DIR}")
    print(f"   Open http://localhost:8080")
    app.run(host='0.0.0.0', port=8080, debug=False)
