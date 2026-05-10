"""
AirEka — Configuration globale : utilisateurs, rôles, constantes
"""

import os

# ─────────────────────────────────────────────
# UTILISATEURS DE DÉMONSTRATION & AUTHENTIFICATION
# ─────────────────────────────────────────────
USERS = {
    'citoyen':   {'name': 'Marie K.',    'role': 'citizen',    'initials': 'MK', 'color': '#00d4ff', 'icon': 'fa-person',      'label_fr': 'Citoyen',   'label_en': 'Citizen'},
    'maire':     {'name': 'Paul N.',     'role': 'decision',   'initials': 'PN', 'color': '#facc15', 'icon': 'fa-landmark',    'label_fr': 'Décideur',  'label_en': 'Decision Maker'},
    'chercheur': {'name': 'Jean T.',     'role': 'researcher', 'initials': 'JT', 'color': '#a855f7', 'icon': 'fa-flask',       'label_fr': 'Chercheur', 'label_en': 'Researcher'},
}
PASSWORDS = {'citoyen': '1234', 'maire': '1234', 'chercheur': '1234'}

# Onglets par rôle : (tab_id, fa_icon, label_key)
ROLE_TABS = {
    'citizen':    [
        ('today',      'fa-sun',            'tab_today'),
        ('my_city',    'fa-city',           'tab_mycity'),
        ('health',     'fa-heart-pulse',    'tab_health'),
        ('alerts',     'fa-bell',           'tab_alerts'),
        ('about',      'fa-circle-info',    'tab_about'),
    ],
    'decision':   [
        ('dashboard',  'fa-chart-pie',      'tab_dashboard'),
        ('analysis',   'fa-chart-line',     'tab_analysis'),
        ('policies',   'fa-file-contract',  'tab_policies'),
        ('about',      'fa-circle-info',    'tab_about'),
    ],
    'researcher': [
        ('stats',      'fa-chart-bar',      'tab_stats'),
        ('models',     'fa-brain',          'tab_models'),
        ('simulation', 'fa-flask-vial',     'tab_simulation'),
        ('api',        'fa-code',           'tab_api'),
        ('about',      'fa-circle-info',    'tab_about'),
    ],
}

# ─────────────────────────────────────────────
# CHEMINS
# ─────────────────────────────────────────────
PARQUET_PATH = os.path.join(os.path.dirname(__file__), 'base_complete.parquet')
