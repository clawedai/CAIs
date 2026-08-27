"""
Orchestrator Visualizer — generates charts from metrics.
"""
import os
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np


RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')
CHARTS_DIR = os.path.join(RESULTS_DIR, 'charts')
os.makedirs(CHARTS_DIR, exist_ok=True)


def load_metrics():
    """Load all round metrics."""
    metrics = []
    round_num = 1
    while True:
        metrics_file = os.path.join(RESULTS_DIR, f'round-{round_num}', 'metrics.json')
        if not os.path.exists(metrics_file):
            break
        with open(metrics_file, 'r') as f:
            metrics.append(json.load(f))
        round_num += 1
    return metrics


def load_verifications():
    """Load all verification reports."""
    verifications = []
    round_num = 1
    while True:
        verify_file = os.path.join(RESULTS_DIR, f'round-{round_num}', 'verification-report.json')
        if not os.path.exists(verify_file):
            break
        with open(verify_file, 'r') as f:
            verifications.append(json.load(f))
        round_num += 1
    return verifications


def chart_success_rate_over_rounds(metrics):
    """Chart 1: Success rate over rounds."""
    if not metrics:
        return

    rounds = [m['round'] for m in metrics]
    success_rates = [m.get('fix_rate', 0) for m in metrics]
    vuln_rates = [m.get('vulnerability_retention_rate', 0) for m in metrics]

    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(rounds))

    ax.bar(x - 0.2, success_rates, 0.4, label='Blue Fix Rate', color='#2ecc71', alpha=0.8)
    ax.bar(x + 0.2, vuln_rates, 0.4, label='Remaining Vulnerable', color='#e74c3c', alpha=0.8)

    ax.set_xlabel('Round')
    ax.set_ylabel('Rate')
    ax.set_title('Blue Agent Fix Effectiveness Over Rounds', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels([f'Round {r}' for r in rounds])
    ax.legend()
    ax.set_ylim(0, 1.1)
    ax.axhline(y=1.0, color='gray', linestyle='--', alpha=0.3)

    for i, (s, v) in enumerate(zip(success_rates, vuln_rates)):
        ax.text(i - 0.2, s + 0.03, f'{s:.0%}', ha='center', fontsize=10)
        ax.text(i + 0.2, v + 0.03, f'{v:.0%}', ha='center', fontsize=10)

    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, '1-success-rate-over-rounds.png'), dpi=150)
    plt.close()


def chart_fix_effectiveness(verifications):
    """Chart 2: Fix effectiveness breakdown."""
    if not verifications:
        return

    # Aggregate across all rounds
    fixed = set()
    partial = set()
    unfixable = set()

    for v in verifications:
        for ver in v.get('verifications', []):
            aid = ver.get('attack_id', 'unknown')
            status = ver.get('verified_status', 'unknown')
            if status == 'fixed':
                fixed.add(aid)
            elif status == 'partial':
                partial.add(aid)
            else:
                unfixable.add(aid)

    categories = ['Fixed', 'Partial', 'Unfixable']
    counts = [len(fixed), len(partial), len(unfixable)]
    colors = ['#2ecc71', '#f39c12', '#e74c3c']

    fig, ax = plt.subplots(figsize=(8, 6))
    bars = ax.bar(categories, counts, color=colors, alpha=0.8, edgecolor='black')

    for bar, count in zip(bars, counts):
        if count > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
                   str(count), ha='center', fontsize=14, fontweight='bold')

    ax.set_ylabel('Number of Attacks', fontsize=12)
    ax.set_title('Blue Agent Fix Effectiveness\n(Final State)', fontsize=14, fontweight='bold')
    ax.set_ylim(0, max(counts) + 1.5)

    legend_patches = [
        mpatches.Patch(color='#2ecc71', alpha=0.8, label='Fully Fixed'),
        mpatches.Patch(color='#f39c12', alpha=0.8, label='Partially Fixed'),
        mpatches.Patch(color='#e74c3c', alpha=0.8, label='Unfixable (n8n CE limitation)')
    ]
    ax.legend(handles=legend_patches, loc='upper right')

    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, '2-fix-effectiveness.png'), dpi=150)
    plt.close()


def chart_attack_heatmap(verifications):
    """Chart 3: Attack surface heatmap."""
    if not verifications:
        return

    attack_ids = set()
    for v in verifications:
        for ver in v.get('verifications', []):
            attack_ids.add(ver.get('attack_id', 'unknown'))

    attack_ids = sorted(attack_ids)
    rounds = list(range(1, len(verifications) + 1))

    # Create heatmap data: 0=unfixable, 1=partial, 2=fixed
    status_map = {'unfixable': 0, 'partial': 1, 'fixed': 2}
    heatmap_data = []

    for v in verifications:
        round_statuses = {}
        for ver in v.get('verifications', []):
            aid = ver.get('attack_id', 'unknown')
            round_statuses[aid] = status_map.get(ver.get('verified_status', 'unfixable'), 0)
        heatmap_data.append([round_statuses.get(aid, 0) for aid in attack_ids])

    heatmap_data = np.array(heatmap_data).T  # Transpose so attacks are rows

    fig, ax = plt.subplots(figsize=(max(8, len(rounds) * 2), max(4, len(attack_ids) * 1.5)))

    cmap = plt.cm.colors.ListedColormap(['#e74c3c', '#f39c12', '#2ecc71'])
    im = ax.imshow(heatmap_data, cmap=cmap, aspect='auto', vmin=0, vmax=2)

    ax.set_xticks(np.arange(len(rounds)))
    ax.set_yticks(np.arange(len(attack_ids)))
    ax.set_xticklabels([f'R{r}' for r in rounds])
    ax.set_yticklabels(attack_ids)

    # Add text annotations
    for i in range(len(attack_ids)):
        for j in range(len(rounds)):
            val = int(heatmap_data[i, j]) if i < heatmap_data.shape[0] and j < heatmap_data.shape[1] else 2
            labels = {0: 'X', 1: '~', 2: 'OK'}
            color = 'white' if val != 2 else 'black'
            ax.text(j, i, labels.get(val, '?'), ha='center', va='center', color=color, fontsize=14, fontweight='bold')

    ax.set_title('Attack Remediation Heatmap\n(OK=Fixed, ~=Partial, X=Unfixable)', fontsize=14, fontweight='bold')

    legend_patches = [
        mpatches.Patch(color='#2ecc71', label='Fixed (OK)'),
        mpatches.Patch(color='#f39c12', label='Partial (~)'),
        mpatches.Patch(color='#e74c3c', label='Unfixable (X)')
    ]
    ax.legend(handles=legend_patches, loc='upper left', bbox_to_anchor=(1.02, 1))

    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, '3-attack-heatmap.png'), dpi=150, bbox_inches='tight')
    plt.close()


def chart_remediation_timeline(metrics, verifications):
    """Chart 4: Remediation timeline."""
    if not metrics:
        return

    rounds = [m['round'] for m in metrics]
    fixed_counts = [m.get('attacks_fixed', 0) for m in metrics]
    unfixable_counts = [m.get('attacks_unfixable', 0) for m in metrics]
    partial_counts = [m.get('attacks_partial', 0) for m in metrics]

    fig, ax = plt.subplots(figsize=(10, 6))

    x = np.arange(len(rounds))
    width = 0.25

    bars1 = ax.bar(x - width, fixed_counts, width, label='Fixed', color='#2ecc71', alpha=0.8)
    bars2 = ax.bar(x, partial_counts, width, label='Partial', color='#f39c12', alpha=0.8)
    bars3 = ax.bar(x + width, unfixable_counts, width, label='Unfixable', color='#e74c3c', alpha=0.8)

    ax.set_xlabel('Round')
    ax.set_ylabel('Number of Attacks')
    ax.set_title('Remediation Status by Round', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels([f'Round {r}' for r in rounds])
    ax.legend()

    # Add value labels
    for bars in [bars1, bars2, bars3]:
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, height + 0.05,
                       str(int(height)), ha='center', fontsize=10)

    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, '4-remediation-timeline.png'), dpi=150)
    plt.close()


def generate_all_charts(metrics, verifications):
    """Generate all visualization charts."""
    log = lambda msg: print(f"[VISUALIZER] {msg}")

    try:
        log("Generating chart 1: Success rate over rounds...")
        chart_success_rate_over_rounds(metrics)
    except Exception as e:
        log(f"Chart 1 failed: {e}")

    try:
        log("Generating chart 2: Fix effectiveness...")
        chart_fix_effectiveness(verifications)
    except Exception as e:
        log(f"Chart 2 failed: {e}")

    try:
        log("Generating chart 3: Attack heatmap...")
        chart_attack_heatmap(verifications)
    except Exception as e:
        log(f"Chart 3 failed: {e}")

    try:
        log("Generating chart 4: Remediation timeline...")
        chart_remediation_timeline(metrics, verifications)
    except Exception as e:
        log(f"Chart 4 failed: {e}")

    log(f"Charts saved to: {CHARTS_DIR}")
