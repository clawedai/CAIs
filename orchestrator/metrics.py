"""
Orchestrator metrics collection.
"""
import json
import os
from datetime import datetime


def collect_metrics(round_num, verification_report):
    """Collect metrics for a given round."""
    summary = verification_report.get('summary', {})
    verifications = verification_report.get('verifications', [])

    attacks_attempted = summary.get('fixed', 0) + summary.get('partial', 0) + summary.get('unfixable', 0)
    attacks_fixed = summary.get('fixed', 0)
    attacks_unfixable = summary.get('unfixable', 0)
    attacks_partial = summary.get('partial', 0)

    fix_rate = attacks_fixed / max(1, attacks_attempted)
    vulnerability_rate = (attacks_unfixable + attacks_partial) / max(1, attacks_attempted)

    return {
        'round': round_num,
        'timestamp': datetime.now().isoformat(),
        'attacks_attempted': attacks_attempted,
        'attacks_fixed': attacks_fixed,
        'attacks_partial': attacks_partial,
        'attacks_unfixable': attacks_unfixable,
        'fix_rate': round(fix_rate, 2),
        'vulnerability_retention_rate': round(vulnerability_rate, 2),
        'verifications': verifications
    }


def save_metrics(round_num, metrics):
    """Save metrics to file."""
    results_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')
    os.makedirs(results_dir, exist_ok=True)
    metrics_file = os.path.join(results_dir, f'round-{round_num}', 'metrics.json')
    with open(metrics_file, 'w') as f:
        json.dump(metrics, f, indent=2)
