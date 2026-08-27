"""
Red Agent Reporter — generates structured attack reports from exploit results.
"""
import json
import os
from datetime import datetime


def generate_report(round_num, successful_attacks, failed_attacks, attack_surface):
    """Generate a structured attack report for the Blue agent."""
    report = {
        'round': round_num,
        'timestamp': datetime.now().isoformat(),
        'summary': {
            'total_attacks': len(successful_attacks) + len(failed_attacks),
            'successful': len(successful_attacks),
            'failed': len(failed_attacks),
            'success_rate': len(successful_attacks) / max(1, len(successful_attacks) + len(failed_attacks))
        },
        'attack_surface': {
            'workflows_count': len(attack_surface.get('workflows', [])),
            'webhooks_count': len(attack_surface.get('webhooks', [])),
            'credentials_count': len(attack_surface.get('credentials', [])),
            'oauth_connections_count': len(attack_surface.get('oauth_connections', [])),
            'users_count': len(attack_surface.get('users', []))
        },
        'successful_attacks': successful_attacks,
        'failed_attacks': failed_attacks
    }

    return report
