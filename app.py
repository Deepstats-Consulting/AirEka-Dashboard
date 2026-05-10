"""
AirEka · IndabaX 2026
Version finale - Tous les bugs corrigés, design premium
"""

import dash
from dash import html, dcc, Input, Output, State, ALL, ctx
import dash_bootstrap_components as dbc

# Chargement des variables d'environnement depuis .env (local) ou secrets HF (production)
try:
    import os as _os
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '.env'))
except ImportError:
    pass

from auth import init_db
init_db()
import pandas as pd
from datetime import datetime
import os
# Import auth
from auth import create_user, authenticate_user, user_exists
import random

# ── Modules AirEka : scheduler email + PDF premium ──────────────────
try:
    from services.email_scheduler import AirEkaScheduler
    _SCHEDULER_AVAILABLE = True
except Exception:
    _SCHEDULER_AVAILABLE = False
    print("[AirEka] email_scheduler.py introuvable ou APScheduler manquant — alertes désactivées")

try:
    from reports.decision_report import generate_decision_report as generate_pdf_report
    _PDF_AVAILABLE = True
except ImportError:
    _PDF_AVAILABLE = False
    print("[AirEka] decision_report.py introuvable — PDF de base utilisé")

from translations import T, t
from config import USERS, PASSWORDS, ROLE_TABS, PARQUET_PATH
from utils.aqi import aqi_color, aqi_bg, aqi_label, aqi_icon, aqi_badge_el, trend_span, rgba_to_rgb
# utils.graphs functions are imported per-module as needed
from components.filter_bar import make_filter_bar
from components.header import make_header
from pages.overview_page import make_overview_fallback



# ─────────────────────────────────────────────
# AUTHENTIFICATION & RÔLES
# ─────────────────────────────────────────────

# Onglets par rôle: (tab_id, fa_icon, label_key)


# ─────────────────────────────────────────────
# DONNÉES — PARQUET + FALLBACK STATIQUE
# ─────────────────────────────────────────────

CITIES_STATIC = [
    {'city': 'Yaoundé',     'region': 'Centre',       'lat': 3.8480,  'lon': 11.5021, 'aqi': 178, 'pm25': 72.3,  'pm10': 118.5, 'no2': 42.8, 'so2': 28.1, 'o3': 38.2, 'trend': 8.3},
    {'city': 'Douala',      'region': 'Littoral',     'lat': 4.0511,  'lon': 9.7679,  'aqi': 165, 'pm25': 68.2,  'pm10': 112.5, 'no2': 38.5, 'so2': 25.2, 'o3': 35.5, 'trend': 6.8},
    {'city': 'Bafoussam',   'region': 'Ouest',        'lat': 5.4781,  'lon': 10.4174, 'aqi': 135, 'pm25': 55.0,  'pm10': 90.2,  'no2': 31.5, 'so2': 20.5, 'o3': 38.5, 'trend': 4.5},
    {'city': 'Mbalmayo',    'region': 'Centre',       'lat': 3.5167,  'lon': 11.5000, 'aqi': 134, 'pm25': 54.2,  'pm10': 89.5,  'no2': 32.1, 'so2': 21.3, 'o3': 34.5, 'trend': 5.1},
    {'city': 'Garoua',      'region': 'Nord',         'lat': 9.3011,  'lon': 13.3975, 'aqi': 145, 'pm25': 58.9,  'pm10': 97.3,  'no2': 35.2, 'so2': 24.5, 'o3': 32.5, 'trend': 5.2},
    {'city': 'Maroua',      'region': 'Extrême-Nord', 'lat': 10.5910, 'lon': 14.3159, 'aqi': 132, 'pm25': 54.3,  'pm10': 89.7,  'no2': 32.1, 'so2': 22.3, 'o3': 34.2, 'trend': 4.2},
    {'city': 'Kousséri',    'region': 'Extrême-Nord', 'lat': 12.0833, 'lon': 15.0333, 'aqi': 128, 'pm25': 52.4,  'pm10': 86.5,  'no2': 30.5, 'so2': 21.8, 'o3': 33.5, 'trend': 3.8},
    {'city': 'Ngaoundéré',  'region': 'Adamaoua',     'lat': 7.3212,  'lon': 13.5839, 'aqi': 112, 'pm25': 46.8,  'pm10': 77.3,  'no2': 28.9, 'so2': 19.5, 'o3': 37.5, 'trend': 2.5},
    {'city': 'Edéa',        'region': 'Littoral',     'lat': 3.8000,  'lon': 10.1333, 'aqi': 142, 'pm25': 58.3,  'pm10': 96.2,  'no2': 35.2, 'so2': 23.1, 'o3': 37.2, 'trend': 4.5},
    {'city': 'Bertoua',     'region': 'Est',          'lat': 4.5750,  'lon': 13.6847, 'aqi': 88,  'pm25': 37.2,  'pm10': 61.5,  'no2': 22.5, 'so2': 14.8, 'o3': 39.5, 'trend': 0.5},
    {'city': 'Bamenda',     'region': 'Nord-Ouest',   'lat': 5.9600,  'lon': 10.1517, 'aqi': 45,  'pm25': 18.7,  'pm10': 31.2,  'no2': 12.4, 'so2': 6.8,  'o3': 48.2, 'trend': -2.5},
    {'city': 'Buea',        'region': 'Sud-Ouest',    'lat': 4.1667,  'lon': 9.2333,  'aqi': 48,  'pm25': 19.5,  'pm10': 32.5,  'no2': 13.2, 'so2': 7.2,  'o3': 46.5, 'trend': -1.2},
    {'city': 'Kribi',       'region': 'Sud',          'lat': 2.9381,  'lon': 9.9101,  'aqi': 38,  'pm25': 15.4,  'pm10': 25.8,  'no2': 9.8,  'so2': 5.2,  'o3': 45.2, 'trend': -2.5},
    {'city': 'Ebolowa',     'region': 'Sud',          'lat': 2.9000,  'lon': 11.1500, 'aqi': 52,  'pm25': 21.6,  'pm10': 35.8,  'no2': 14.2, 'so2': 8.5,  'o3': 42.1, 'trend': -1.2},
    {'city': 'Bafia',       'region': 'Centre',       'lat': 4.7500,  'lon': 11.2300, 'aqi': 171, 'pm25': 69.8,  'pm10': 115.2, 'no2': 41.2, 'so2': 26.5, 'o3': 36.8, 'trend': 7.2},
    {'city': 'Guider',      'region': 'Nord',         'lat': 9.9333,  'lon': 13.9500, 'aqi': 118, 'pm25': 48.2,  'pm10': 79.6,  'no2': 30.5, 'so2': 20.5, 'o3': 34.5, 'trend': 3.2},
    {'city': 'Kumbo',       'region': 'Nord-Ouest',   'lat': 6.2090,  'lon': 10.6717, 'aqi': 38,  'pm25': 15.1,  'pm10': 25.2,  'no2': 10.2, 'so2': 5.5,  'o3': 49.5, 'trend': -3.2},
    {'city': 'Limbe',       'region': 'Sud-Ouest',    'lat': 4.0167,  'lon': 9.2167,  'aqi': 42,  'pm25': 17.3,  'pm10': 28.8,  'no2': 11.5, 'so2': 6.2,  'o3': 47.8, 'trend': -1.8},
    {'city': 'Dschang',     'region': 'Ouest',        'lat': 5.4500,  'lon': 10.0667, 'aqi': 72,  'pm25': 30.1,  'pm10': 49.8,  'no2': 22.5, 'so2': 14.2, 'o3': 46.5, 'trend': -1.5},
    {'city': 'Tibati',      'region': 'Adamaoua',     'lat': 6.4667,  'lon': 12.6167, 'aqi': 95,  'pm25': 39.5,  'pm10': 65.2,  'no2': 25.5, 'so2': 16.5, 'o3': 39.5, 'trend': 1.2},
]


# "api" | "parquet" | "static"
_DATA_SOURCE = "static"

def _api_banner():
    """Bannière affichée quand l'API est indisponible."""
    if _DATA_SOURCE == "api":
        return None
    msg = (
        "API temporairement indisponible : utilisation du cache local (parquet)"
        if _DATA_SOURCE == "parquet"
        else "API temporairement indisponible : utilisation des données statiques"
    )
    return dbc.Alert(
        [html.I(className="fas fa-exclamation-triangle me-2"), msg],
        color="warning",
        dismissable=True,
        id="api-status-banner",
        style={"margin": "0", "borderRadius": "0", "fontSize": "0.85rem"},
    )

# ── Pré-réveil du HF Space (envoyé AVANT load_data, sans attendre la réponse) ─
def _prewake_api():
    """Envoie un ping /health en arrière-plan pour réveiller le HF Space
    pendant que l'utilisateur voit la page de login."""
    import threading, requests as _req, os as _os
    _base = _os.environ.get("API_BASE", "https://shun004-aireka-api.hf.space")
    def _ping():
        try:
            _req.get(f"{_base}/health", timeout=60)
            print("[AirEka] HF Space réveillé ✓")
        except Exception:
            pass
    threading.Thread(target=_ping, daemon=True, name="AirEka-PreWake").start()

_prewake_api()  # Démarre immédiatement


def _load_parquet():
    """Charge les villes depuis le fichier parquet local (< 200ms)."""
    if not os.path.exists(PARQUET_PATH):
        return None, None
    df = pd.read_parquet(PARQUET_PATH)
    cities_list = []
    for city_name, grp in df.groupby('city_indabax'):
        last = grp.sort_values('time').iloc[-1]
        cities_list.append({
            'city':   city_name,
            'region': last['region_indabax'],
            'lat':    float(last['latitude']),
            'lon':    float(last['longitude']),
            'aqi':    int(last['aqi_global']),
            'pm25':   round(float(last['pm2_5']), 1),
            'pm10':   round(float(last['pm10']), 1),
            'no2':    round(float(last['no2']), 1),
            'so2':    round(float(last['so2']), 1),
            'o3':     round(float(last['o3']), 1),
            'trend':  round(float(grp['aqi_global'].pct_change().mean() * 100), 1) if len(grp) > 1 else 0.0,
        })
    return cities_list, df


def load_data():
    """
    Charge les villes en priorisant la vitesse de démarrage :
    1. Parquet local  → instantané (< 200ms)
    2. API AirEka     → plus récent, mais réseau (lancé en background si parquet OK)
    3. Données statiques → dernier recours
    """
    global _DATA_SOURCE

    # ── 1. Parquet local — PRIORITÉ (aucun réseau, < 200ms) ───────────────
    try:
        cities_list, df = _load_parquet()
        if cities_list and len(cities_list) >= 10:
            print(f"[AirEka] {len(cities_list)} villes chargées depuis le parquet (démarrage rapide)")
            _DATA_SOURCE = "parquet"
            return cities_list, df
    except Exception as e:
        print(f"[AirEka] Erreur parquet: {e}")

    # ── 2. API AirEka (seulement si pas de parquet) ────────────────────────
    try:
        from api.client import AirEkaAPI, TIMEOUT_BOOT
        api = AirEkaAPI(timeout=TIMEOUT_BOOT)
        if api.is_available():
            cities = api.get_all_cities()
            if cities and len(cities) >= 10:
                print(f"[AirEka] {len(cities)} villes chargées depuis l'API")
                _DATA_SOURCE = "api"
                return cities, None
    except Exception as e:
        print(f"[AirEka] API non disponible: {e}")

    # ── 3. Données statiques (dernier recours) ────────────────────────────
    print("[AirEka] Utilisation des données statiques (CITIES_STATIC)")
    _DATA_SOURCE = "static"
    return CITIES_STATIC, None

# ── Chargement initial (bootstrap) ───────────────────────────────────────────
# On charge une fois au démarrage pour initialiser les dropdowns.
# Les callbacks utilisent get_cities_data() (TTL 2 min) pour rester à jour.
from utils.city import get_cities_data, get_regions, get_national_stats, resolve_city as _resolve_city

CITIES_DATA, DF_RAW = load_data()

# ── Préchauffage du cache en arrière-plan ─────────────────────────────────────
from api.client import warm_cache_background
warm_cache_background(CITIES_DATA, top_n=8)

# Pré-peupler le cache city_utils avec les données déjà chargées
from utils.city import _cities_cache, _cities_lock
import time as _time
with _cities_lock:
    if not _cities_cache['data']:
        _cities_cache['data'] = CITIES_DATA
        _cities_cache['ts'] = _time.time()

REGIONS = get_regions(CITIES_DATA)
_nat = get_national_stats(CITIES_DATA)
NATIONAL = {
    'aqi':  _nat['aqi'],
    'pm25': _nat['pm25'],
    'pm10': round(sum(c.get('pm10', 0) for c in CITIES_DATA) / max(len(CITIES_DATA), 1), 1),
    'no2':  _nat['no2'],
}

# ─────────────────────────────────────────────
# FONCTIONS UTILITAIRES AQI
# ─────────────────────────────────────────────

for c in CITIES_DATA:
    c['color'] = aqi_color(c['aqi'])

# ── Initialisation du scheduler d'alertes email ──────────────────────
if _SCHEDULER_AVAILABLE:
    try:
        _email_scheduler = AirEkaScheduler(CITIES_DATA)
    except Exception as _e:
        _email_scheduler = None
        print(f"[AirEka] Scheduler init échoué : {_e}")
else:
    _email_scheduler = None

# ─────────────────────────────────────────────
# APPLICATION DASH
# ─────────────────────────────────────────────
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
    title='AirEka : Cameroun',
)
server = app.server

# ─────────────────────────────────────────────
# INDEX STRING — CSS GLOBAL COMPLET (identique à votre version)
# ─────────────────────────────────────────────

app.index_string = '''<!DOCTYPE html>
<html lang="fr" data-theme="dark">
<head>
    {%metas%}
    <title>AirEka : Cameroun</title>
    {%favicon%}
    {%css%}

    <!-- Fonts -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    
    <!-- Flag icons pour les pays -->
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flag-icon-css@3.5.0/css/flag-icon.min.css">

    <!-- Font Awesome 6 -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css" crossorigin="anonymous">

    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">

    <style>
    /* Cacher le chatbot sur la page de connexion */
    body.on-login-page #chatbot-global,
    body.on-login-page #chatbot-fab,
    body.on-login-page #chatbot-panel,
    body.on-login-page .pdf-fab {
        display: none !important;
        visibility: hidden !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }

    .simulate-btn-hover:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(255,145,0,0.4);
    }
    .pdf-fab:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(255,23,68,0.55) !important;
    }
    .pdf-fab:hover #pdf-btn-label {
        max-width: 120px !important;
        margin-left: 8px !important;
    }

    /* ══════════════════════════════════════════════════════════════
    RESPONSIVE HEADER — Fixe et centré
    ══════════════════════════════════════════════════════════════ */
    #app-header {
        position: sticky;
        top: 0;
        left: 0;
        right: 0;
        width: 100%;
        z-index: 500;
        height: var(--header-h);
        background: var(--header-bg);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border-bottom: 1px solid var(--border);
        box-shadow: var(--shadow-sm);
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 24px;
        gap: 16px;
        transition: background var(--ease), border-color var(--ease);
        box-sizing: border-box;
    }
    
    .logo-wrap {
        display: flex;
        align-items: center;
        gap: 10px;
        flex-shrink: 0;
        text-decoration: none;
        min-width: auto;
    }
    
    #nav-tabs-bar {
        display: flex;
        align-items: center;
        gap: 4px;
        flex: 1;
        overflow-x: auto;
        overflow-y: hidden;
        scrollbar-width: none;
        padding: 0 8px;
        justify-content: center;
    }
    
    /* Responsive header pour petits écrans */
    @media (max-width: 1024px) {
        #app-header { padding: 0 16px; gap: 8px; }
        .logo-text { font-size: 13px; }
        .nav-tab-btn { padding: 4px 10px; font-size: 11px; }
        .role-badge span { display: none; }
        .user-avatar { width: 28px; height: 28px; font-size: 10px; }
        .hdr-btn-text { padding: 0 6px; font-size: 10px; }
        #header-clock { font-size: 9px; }
    }

    @media (max-width: 768px) {
        #app-header {
            padding: 8px 12px;
            gap: 6px;
            flex-wrap: wrap;
            height: auto;
        }
        .logo-wrap { flex: 1; }
        .logo-sub { display: none; }
        .logo-text { font-size: 12px; }
        .live-badge { display: none; }
        #header-clock { display: none; }
        /* Nav tabs — pleine largeur, défilement horizontal */
        #nav-tabs-bar {
            width: calc(100% + 24px);
            margin-left: -12px;
            order: 3;
            justify-content: flex-start;
            overflow-x: auto;
            flex-wrap: nowrap;
            -webkit-overflow-scrolling: touch;
            scroll-snap-type: x mandatory;
            gap: 2px;
            padding: 6px 12px;
            border-top: 1px solid var(--border);
        }
        .nav-tab-btn {
            flex-shrink: 0;
            padding: 6px 12px;
            font-size: 11px;
            scroll-snap-align: start;
            white-space: nowrap;
        }
        .nav-tab-btn span { display: none; }
        .role-badge { padding: 2px 6px; font-size: 9px; }
        .role-badge span { display: none; }
        .user-avatar { width: 26px; height: 26px; font-size: 9px; }
        .hdr-btn-logout span { display: none; }
        .hdr-btn-logout { padding: 5px 8px; }
        .hdr-sep { display: none; }
    }
    
    /* Contenu principal responsive */
    #main-content {
        padding: 16px 24px;
        max-width: 1600px;
        margin: 0 auto;
        width: 100%;
        box-sizing: border-box;
    }
    
    @media (max-width: 768px) {
        #main-content {
            padding: 12px 16px;
        }
    }

    /* Effet hover pour les cartes de politiques */
    .policy-card-hover:hover {
        transform: translateY(-3px);
        box-shadow: var(--shadow-md);
        border-color: var(--border-hover) !important;
    }

    .forecast-card-hover:hover {
        transform: translateY(-3px);
        box-shadow: var(--shadow-md);
    }

    /* Correction des couleurs pour les inputs en mode dark/light */
    .ac-dropdown .Select-control {
        background: var(--bg-input) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        min-height: 40px !important;
        box-shadow: none !important;
        transition: all 0.2s ease !important;
    }
    
    .ac-dropdown .Select-control:hover {
        border-color: var(--border-hover) !important;
    }
    
        /* Effets hover pour les cartes KPI */
    .kpi-card-hover:hover {
        transform: translateY(-4px);
        box-shadow: var(--shadow-md);
        border-color: var(--kpi-accent, var(--cyan)) !important;
    }
    
    /* Effets hover pour les cartes de régions prioritaires */
    .region-card-hover:hover {
        transform: translateY(-2px);
        box-shadow: var(--shadow-md);
        border-color: var(--border-hover) !important;
    }

    .ac-dropdown.is-focused .Select-control {
        border-color: var(--border-focus) !important;
        box-shadow: 0 0 0 2px var(--cyan-dim) !important;
    }
    
    .ac-dropdown .Select-value-label {
        color: var(--text-primary) !important;
        font-size: 13px !important;
        font-weight: 500 !important;
    }
    
    .ac-dropdown .Select-placeholder {
        color: var(--text-muted) !important;
        font-size: 13px !important;
    }
    
    .ac-dropdown .Select-arrow {
        border-top-color: var(--text-secondary) !important;
    }
    
    .ac-dropdown .Select-menu-outer {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        box-shadow: var(--shadow-lg) !important;
        overflow: hidden !important;
        z-index: 1000 !important;
    }
    
    .ac-dropdown .Select-option {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        font-size: 13px !important;
        padding: 10px 14px !important;
        transition: background 0.2s ease !important;
    }
    
    .ac-dropdown .Select-option.is-focused {
        background: var(--bg-surface) !important;
    }
    
    .ac-dropdown .Select-option.is-selected {
        background: var(--cyan-dim) !important;
        color: var(--cyan) !important;
    }
    
    /* Style pour l'input email */
    input[type="email"] {
        font-family: 'Inter', sans-serif !important;
    }
    
    input[type="email"]:focus {
        border-color: var(--border-focus) !important;
        box-shadow: 0 0 0 2px var(--cyan-dim) !important;
    }
    
    /* Correction du sélecteur d'heure */
    #notif-hour .Select-control {
        width: 120px !important;
    }
    
    /* Pour que le dropdown ne soit pas coupé */
    .card {
        overflow: visible !important;
    }
    
    /* Stabiliser l'ouverture des dropdowns - éviter le clignotement */
    .ac-dropdown .Select-menu-outer,
    .Select-menu-outer {
        position: absolute !important;
        z-index: 9999 !important;
        animation: none !important;
        transition: none !important;
    }
    
    /* Amélioration des checkboxes */
    .dash-checklist input {
        margin-right: 8px !important;
        accent-color: var(--cyan) !important;
    }
    
    .dash-checklist label {
        color: var(--text-primary) !important;
        font-size: 12px !important;
        cursor: pointer !important;
    }

    /* ══════════════════════════════════════════════════════════════
       VARIABLES CSS — Source de vérité unique pour les 2 thèmes
       ══════════════════════════════════════════════════════════════ */
    :root,
    [data-theme="dark"] {
        /* Fonds */
        --bg-base:       #070d1a;
        --bg-surface:    #0d1526;
        --bg-card:       #111e35;
        --bg-card-hover: #162240;
        --bg-input:      #0a1120;
        --bg-overlay:    rgba(7,13,26,0.92);

        /* Bordures */
        --border:        #1e3058;
        --border-hover:  #2a4070;
        --border-focus:  #00d4ff;

        /* Textes */
        --text-primary:  #e8f0fe;
        --text-secondary:#7a90b5;
        --text-muted:    #3d5070;
        --text-invert:   #07101f;

        /* Accents lumineux */
        --cyan:          #00d4ff;
        --cyan-glow:     rgba(0,212,255,0.15);
        --cyan-dim:      rgba(0,212,255,0.08);
        --green:         #00e676;
        --green-glow:    rgba(0,230,118,0.15);
        --yellow:        #ffee58;
        --orange:        #ff9100;
        --red:           #ff1744;
        --purple:        #d500f9;
        --violet:        #7c3aed;

        /* AQI couleurs */
        --aqi-good:      #00e676;
        --aqi-mod:       #ffee58;
        --aqi-sens:      #ff9100;
        --aqi-bad:       #ff1744;
        --aqi-vbad:      #d500f9;

        /* Rôles */
        --citizen-color:    #00d4ff;
        --decision-color:   #facc15;
        --researcher-color: #a855f7;
        --doctor-color:     #34d399;

        /* Header */
        --header-bg:   rgba(11,21,42,0.95);
        --header-h:    58px;

        /* Ombres */
        --shadow-sm:  0 2px 8px rgba(0,0,0,0.4);
        --shadow-md:  0 4px 20px rgba(0,0,0,0.5);
        --shadow-lg:  0 8px 40px rgba(0,0,0,0.6);
        --shadow-glow-cyan:  0 0 20px rgba(0,212,255,0.25);
        --shadow-glow-green: 0 0 20px rgba(0,230,118,0.25);

        /* Transitions */
        --ease: 0.22s cubic-bezier(0.4,0,0.2,1);
    }

    [data-theme="light"] {
        --bg-base:       #f0f4f8;
        --bg-surface:    #e8eef5;
        --bg-card:       #ffffff;
        --bg-card-hover: #f5f8fc;
        --bg-input:      #f8fafc;
        --bg-overlay:    rgba(240,244,248,0.95);
        --border:        #c8d8ea;
        --border-hover:  #a0b8d0;
        --border-focus:  #0284c7;
        --text-primary:  #0f1f35;
        --text-secondary:#4a6080;
        --text-muted:    #90a8c0;
        --text-invert:   #ffffff;
        --cyan:          #0284c7;
        --cyan-glow:     rgba(2,132,199,0.12);
        --cyan-dim:      rgba(2,132,199,0.06);
        --green:         #16a34a;
        --green-glow:    rgba(22,163,74,0.12);
        --yellow:        #d97706;
        --orange:        #ea580c;
        --red:           #dc2626;
        --purple:        #9333ea;
        --violet:        #7c3aed;
        --aqi-good:      #16a34a;
        --aqi-mod:       #c2770a;
        --aqi-sens:      #ea580c;
        --aqi-bad:       #dc2626;
        --aqi-vbad:      #9333ea;
        --citizen-color:    #0284c7;
        --decision-color:   #b45309;
        --researcher-color: #7c3aed;
        --doctor-color:     #059669;
        --header-bg:   rgba(255,255,255,0.97);
        --shadow-sm:  0 1px 4px rgba(0,0,0,0.08);
        --shadow-md:  0 4px 16px rgba(0,0,0,0.1);
        --shadow-lg:  0 8px 32px rgba(0,0,0,0.12);
        --shadow-glow-cyan:  0 0 12px rgba(2,132,199,0.2);
        --shadow-glow-green: 0 0 12px rgba(22,163,74,0.2);
    }

    /* ══════════════════════════════════════════════════════════════
       RESET & BASE
       ══════════════════════════════════════════════════════════════ */
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    html { scroll-behavior: smooth; }

    body {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        background: var(--bg-base);
        color: var(--text-primary);
        min-height: 100vh;
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
        transition: background var(--ease), color var(--ease);
        overflow-x: hidden;
    }

    code, .mono {
        font-family: 'JetBrains Mono', 'Fira Code', monospace;
    }

    /* ══════════════════════════════════════════════════════════════
       SCROLLBAR
       ══════════════════════════════════════════════════════════════ */
    ::-webkit-scrollbar { width: 5px; height: 5px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 99px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--border-hover); }

    /* ══════════════════════════════════════════════════════════════
       ANIMATIONS
       ══════════════════════════════════════════════════════════════ */
    @keyframes fadeUp {
        from { opacity: 0; transform: translateY(12px); }
        to   { opacity: 1; transform: translateY(0); }
    }
    @keyframes fadeIn {
        from { opacity: 0; }
        to   { opacity: 1; }
    }
    @keyframes slideRight {
        from { transform: translateX(-8px); opacity: 0; }
        to   { transform: translateX(0);   opacity: 1; }
    }
    @keyframes pulse-ring {
        0%,100% { box-shadow: 0 0 0 0 rgba(0,230,118,0.4); }
        50%     { box-shadow: 0 0 0 6px rgba(0,230,118,0); }
    }
    @keyframes spin {
        to { transform: rotate(360deg); }
    }
    @keyframes shimmer {
        0%   { background-position: -200% 0; }
        100% { background-position:  200% 0; }
    }
    @keyframes blink-live {
        0%,100% { opacity: 1; }
        50%     { opacity: 0.4; }
    }

    .anim-fade-up  { animation: fadeUp  0.3s ease forwards; }
    .anim-fade-in  { animation: fadeIn  0.25s ease forwards; }
    .anim-slide-r  { animation: slideRight 0.25s ease forwards; }

    /* Entrée progressive des cartes */
    .stagger > *:nth-child(1) { animation: fadeUp 0.3s 0.05s ease both; }
    .stagger > *:nth-child(2) { animation: fadeUp 0.3s 0.10s ease both; }
    .stagger > *:nth-child(3) { animation: fadeUp 0.3s 0.15s ease both; }
    .stagger > *:nth-child(4) { animation: fadeUp 0.3s 0.20s ease both; }
    .stagger > *:nth-child(5) { animation: fadeUp 0.3s 0.25s ease both; }
    .stagger > *:nth-child(n+6) { animation: fadeUp 0.3s 0.30s ease both; }

    /* ══════════════════════════════════════════════════════════════
       HEADER — Sticky glass-effect
       ══════════════════════════════════════════════════════════════ */
    #app-header {
        position: sticky;
        top: 0;
        z-index: 500;
        height: var(--header-h);
        background: var(--header-bg);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border-bottom: 1px solid var(--border);
        box-shadow: var(--shadow-sm);
        display: flex;
        align-items: center;
        padding: 0 20px;
        gap: 12px;
        transition: background var(--ease), border-color var(--ease);
    }

    /* Logo */
    .logo-wrap {
        display: flex;
        align-items: center;
        gap: 10px;
        flex-shrink: 0;
        text-decoration: none;
        min-width: 170px;
    }
    .logo-icon {
        width: 36px; height: 36px;
        border-radius: 10px;
        background: linear-gradient(135deg, #003a20, #005a30);
        border: 1.5px solid rgba(0,230,118,0.4);
        display: flex; align-items: center; justify-content: center;
        color: var(--green);
        font-size: 16px;
        box-shadow: 0 0 12px rgba(0,230,118,0.2);
        flex-shrink: 0;
    }
    .logo-text { font-size: 15px; font-weight: 700; color: var(--text-primary); letter-spacing: -0.02em; }
    .logo-sub  { font-size: 9px;  color: var(--text-secondary); letter-spacing: 0.05em; text-transform: uppercase; }

    /* Live badge */
    .live-badge {
        display: flex;
        align-items: center;
        gap: 6px;
        background: rgba(0,230,118,0.1);
        border: 1px solid rgba(0,230,118,0.3);
        border-radius: 99px;
        padding: 4px 10px;
        font-size: 10px;
        font-weight: 700;
        color: var(--green);
        letter-spacing: 0.08em;
        white-space: nowrap;
        flex-shrink: 0;
    }
    .live-dot {
        width: 7px; height: 7px;
        border-radius: 50%;
        background: var(--green);
        animation: pulse-ring 2s infinite;
        flex-shrink: 0;
    }

    /* Tabs nav (centre du header) */
    #nav-tabs-bar {
        display: flex;
        align-items: center;
        gap: 2px;
        flex: 1;
        overflow-x: auto;
        overflow-y: hidden;
        scrollbar-width: none;
        padding: 0 4px;
    }
    #nav-tabs-bar::-webkit-scrollbar { display: none; }

    .nav-tab-btn {
        display: flex;
        align-items: center;
        gap: 6px;
        padding: 6px 12px;
        border-radius: 8px;
        border: none;
        background: transparent;
        color: var(--text-secondary);
        font-size: 12.5px;
        font-weight: 500;
        cursor: pointer;
        white-space: nowrap;
        transition: all var(--ease);
        font-family: inherit;
        position: relative;
    }
    .nav-tab-btn:hover {
        background: var(--bg-card);
        color: var(--text-primary);
    }
    .nav-tab-btn.active {
        background: var(--tab-color, var(--cyan-dim));
        color: var(--tab-accent, var(--cyan));
        font-weight: 600;
    }
    .nav-tab-btn.active::after {
        content: '';
        position: absolute;
        bottom: -1px;
        left: 8px; right: 8px;
        height: 2px;
        border-radius: 99px;
        background: var(--tab-accent, var(--cyan));
        animation: fadeIn 0.2s ease;
    }

    /* Rôle badge dans le header */
    .role-badge {
        display: flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: 99px;
        border: 1px solid;
        font-size: 11px;
        font-weight: 600;
        white-space: nowrap;
        flex-shrink: 0;
    }

    /* Avatar utilisateur */
    .user-avatar {
        width: 32px; height: 32px;
        border-radius: 50%;
        border: 2px solid;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 11px;
        font-weight: 700;
        flex-shrink: 0;
    }

    /* Boutons header */
    .hdr-btn {
        width: 32px; height: 32px;
        border-radius: 8px;
        border: 1px solid var(--border);
        background: transparent;
        color: var(--text-secondary);
        cursor: pointer;
        display: flex; align-items: center; justify-content: center;
        font-size: 13px;
        transition: all var(--ease);
        font-family: inherit;
        flex-shrink: 0;
    }
    .hdr-btn:hover {
        background: var(--bg-card);
        color: var(--text-primary);
        border-color: var(--border-hover);
    }
    .hdr-btn-text {
        padding: 0 10px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.04em;
        width: auto;
    }
    .hdr-btn-logout {
        color: #ff4d6d;
        border-color: rgba(255,77,109,0.3);
        gap: 5px;
        width: auto;
        padding: 0 10px;
        font-size: 12px;
        font-weight: 600;
    }
    .hdr-btn-logout:hover {
        background: rgba(255,77,109,0.08);
        color: #ff4d6d;
        border-color: rgba(255,77,109,0.5);
    }
    .hdr-sep {
        width: 1px; height: 24px;
        background: var(--border);
        flex-shrink: 0;
    }

    /* ══════════════════════════════════════════════════════════════
       FILTER BAR
       ══════════════════════════════════════════════════════════════ */
    #filter-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        padding: 10px 16px;
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 12px;
        margin-bottom: 16px;
        animation: fadeUp 0.3s ease;
        position: relative;
        z-index: 200;
    }
    .filter-label {
        font-size: 9px;
        font-weight: 700;
        color: var(--text-muted);
        letter-spacing: 0.1em;
        text-transform: uppercase;
        display: block;
        margin-bottom: 3px;
    }
    .filter-stat {
        font-size: 13px;
        font-weight: 600;
        color: var(--text-primary);
    }
    .filter-stat span {
        color: var(--text-secondary);
        font-weight: 400;
        font-size: 12px;
    }

    /* ══════════════════════════════════════════════════════════════
       CARDS
       ══════════════════════════════════════════════════════════════ */
    .card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 16px 18px;
        transition: background var(--ease), border-color var(--ease), box-shadow var(--ease), transform var(--ease);
    }
    .card:hover {
        background: var(--bg-card-hover);
        border-color: var(--border-hover);
        box-shadow: var(--shadow-md);
        transform: translateY(-1px);
    }
    .card-flat { background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 16px 18px; }

    /* Section title inside card */
    .section-title {
        font-size: 10px;
        font-weight: 700;
        color: var(--text-secondary);
        text-transform: uppercase;
        letter-spacing: 0.1em;
        display: flex;
        align-items: center;
        gap: 6px;
        margin-bottom: 14px;
    }
    .section-title i { color: var(--cyan); }

    /* KPI card */
    .kpi-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 16px 18px;
        transition: all var(--ease);
        position: relative;
        overflow: hidden;
    }
    .kpi-card:hover {
        border-color: var(--kpi-accent, var(--cyan));
        box-shadow: 0 4px 20px rgba(0,0,0,0.3), 0 0 0 1px var(--kpi-accent, var(--cyan)) inset;
        transform: translateY(-2px);
    }
    .kpi-card::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 2px;
        background: var(--kpi-accent, var(--cyan));
        opacity: 0;
        transition: opacity var(--ease);
    }
    .kpi-card:hover::before { opacity: 1; }
    .kpi-label { font-size: 9px; font-weight: 700; color: var(--text-secondary); letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 8px; }
    .kpi-value { font-size: 26px; font-weight: 800; letter-spacing: -0.03em; color: var(--text-primary); line-height: 1; margin-bottom: 6px; }
    .kpi-trend { font-size: 11px; font-weight: 500; color: var(--text-secondary); }
    .kpi-bar { height: 2px; border-radius: 99px; background: var(--border); margin-top: 10px; }
    .kpi-bar-fill { height: 100%; border-radius: 99px; transition: width 0.6s ease; }

    /* ══════════════════════════════════════════════════════════════
       BADGES AQI
       ══════════════════════════════════════════════════════════════ */
    .aqi-badge {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        border-radius: 99px;
        padding: 3px 10px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.02em;
    }
    .aqi-good      { background: rgba(0,230,118,0.12); color: var(--aqi-good);  border: 1px solid rgba(0,230,118,0.25); }
    .aqi-moderate  { background: rgba(255,238,88,0.12); color: var(--aqi-mod);  border: 1px solid rgba(255,238,88,0.25); }
    .aqi-sensitive { background: rgba(255,145,0,0.12);  color: var(--aqi-sens); border: 1px solid rgba(255,145,0,0.25); }
    .aqi-bad       { background: rgba(255,23,68,0.12);  color: var(--aqi-bad);  border: 1px solid rgba(255,23,68,0.25); }
    .aqi-very-bad  { background: rgba(213,0,249,0.12);  color: var(--aqi-vbad); border: 1px solid rgba(213,0,249,0.25); }

    /* ══════════════════════════════════════════════════════════════
       DASH DROPDOWN — override dark & light
       ══════════════════════════════════════════════════════════════ */
    .ac-dropdown .Select-control {
        background: var(--bg-input) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        min-height: 34px !important;
        box-shadow: none !important;
        transition: border-color var(--ease) !important;
    }
    .ac-dropdown .Select-control:hover { border-color: var(--border-hover) !important; }
    .ac-dropdown.is-focused .Select-control { border-color: var(--border-focus) !important; box-shadow: 0 0 0 3px var(--cyan-dim) !important; }
    .ac-dropdown .Select-value-label { color: var(--text-primary) !important; font-size: 13px !important; font-weight: 500 !important; }
    .ac-dropdown .Select-placeholder { color: var(--text-muted) !important; font-size: 13px !important; }
    .ac-dropdown .Select-arrow { border-top-color: var(--text-secondary) !important; }
    .ac-dropdown .Select-menu-outer {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        box-shadow: var(--shadow-lg) !important;
        overflow: hidden;
    }
    .ac-dropdown .Select-option { color: var(--text-primary) !important; background: var(--bg-card) !important; font-size: 13px !important; }
    .ac-dropdown .Select-option.is-focused { background: var(--bg-surface) !important; }
    .ac-dropdown .Select-option.is-selected { background: var(--cyan-dim) !important; color: var(--cyan) !important; }

    /* ══════════════════════════════════════════════════════════════
       DASH RC-SLIDER
       ══════════════════════════════════════════════════════════════ */
    .rc-slider-rail        { background: var(--border) !important; height: 4px !important; }
    .rc-slider-track       { background: var(--cyan) !important; height: 4px !important; }
    .rc-slider-handle      { border-color: var(--cyan) !important; background: var(--cyan) !important; width: 16px !important; height: 16px !important; margin-top: -6px !important; }
    .rc-slider-handle:hover{ box-shadow: 0 0 0 6px var(--cyan-dim) !important; }
    .rc-slider-mark-text   { color: var(--text-secondary) !important; font-size: 10px !important; font-family: inherit !important; }

    /* ══════════════════════════════════════════════════════════════
       PLOTLY — masquer toolbar, fond transparent
       ══════════════════════════════════════════════════════════════ */
    .js-plotly-plot .plotly .modebar-container { display: none !important; }
    .js-plotly-plot { width: 100% !important; }

    /* ══════════════════════════════════════════════════════════════
       LEAFLET MAP
       ══════════════════════════════════════════════════════════════ */
    .leaflet-container {
        border-radius: 10px !important;
        font-family: 'Inter', sans-serif !important;
    }
    /* Frontières régionales : laisse passer les clics vers les marqueurs */
    .cameroon-border-layer {
        pointer-events: none !important;
    }

    .leaflet-popup-content-wrapper {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border-radius: 14px !important;
        border: 1px solid var(--border) !important;
        box-shadow: 0 8px 32px rgba(0,0,0,0.45) !important;
        padding: 0 !important;
        overflow: hidden !important;
    }
    .leaflet-popup-content {
        margin: 0 !important;
        width: auto !important;
    }
    .leaflet-popup-tip { background: var(--bg-card) !important; }
    .leaflet-popup-close-button {
        color: var(--text-muted) !important;
        font-size: 18px !important;
        top: 6px !important; right: 8px !important;
    }
    .leaflet-tooltip {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 12px !important;
        font-weight: 600 !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3) !important;
        padding: 5px 10px !important;
    }
    .leaflet-tooltip::before { border-top-color: var(--border) !important; }

    /* ══════════════════════════════════════════════════════════════
       SKELETON LOADER
       ══════════════════════════════════════════════════════════════ */
    .skeleton {
        background: linear-gradient(90deg,
            var(--bg-card) 25%,
            var(--bg-surface) 50%,
            var(--bg-card) 75%);
        background-size: 200% 100%;
        animation: shimmer 1.5s infinite;
        border-radius: 8px;
    }

    /* ══════════════════════════════════════════════════════════════
       PAGE LOGIN
       ══════════════════════════════════════════════════════════════ */
    #login-wrapper {
        background: transparent;
        min-height: 100vh;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 24px;
        position: relative;
        overflow: hidden;
    }
    .login-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 20px;
        padding: 36px;
        width: 100%;
        max-width: 420px;
        box-shadow: var(--shadow-lg);
        animation: fadeUp 0.4s ease;
        position: relative;
        z-index: 1;
    }
    .login-input {
        width: 100%;
        background: var(--bg-input) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        color: var(--text-primary) !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 13px !important;
        padding: 11px 14px !important;
        outline: none !important;
        transition: border-color var(--ease) !important;
        box-sizing: border-box !important;
    }
    .login-input:focus { border-color: var(--border-focus) !important; box-shadow: 0 0 0 3px var(--cyan-dim) !important; }
    .login-input::placeholder { color: var(--text-muted) !important; }
    .login-btn-main {
        width: 100%;
        padding: 12px;
        border-radius: 10px;
        border: none;
        background: linear-gradient(135deg, #00a86b 0%, #0084cc 100%);
        color: #ffffff;
        font-size: 14px;
        font-weight: 700;
        cursor: pointer;
        font-family: 'Inter', sans-serif;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        box-shadow: 0 4px 16px rgba(0,168,107,0.35);
        transition: opacity var(--ease), transform var(--ease);
    }
    .login-btn-main:hover { opacity: 0.92; transform: translateY(-1px); }
    .login-btn-main:active { transform: translateY(0); }
    .demo-btn {
        background: var(--bg-input);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 10px 12px;
        cursor: pointer;
        text-align: left;
        width: 100%;
        font-family: 'Inter', sans-serif;
        transition: border-color var(--ease), background var(--ease), transform var(--ease);
    }
    .demo-btn:hover {
        border-color: var(--border-hover);
        background: var(--bg-surface);
        transform: translateY(-1px);
    }

    /* ══════════════════════════════════════════════════════════════
       PAGE CONTENT
       ══════════════════════════════════════════════════════════════ */
    #page-content { animation: fadeIn 0.2s ease; }
    #tab-content  { animation: fadeUp 0.25s ease; min-height: 300px; }

    #dashboard-wrapper {
        background: var(--bg-base);
        min-height: 100vh;
        transition: background var(--ease);
    }
    #main-content {
        padding: 16px 20px;
        max-width: 1600px;
        margin: 0 auto;
    }

    /* ══════════════════════════════════════════════════════════════
       RANKING LIST
       ══════════════════════════════════════════════════════════════ */
    .rank-row {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 7px 0;
        border-bottom: 1px solid var(--border);
        transition: background var(--ease);
        cursor: default;
    }
    .rank-row:last-child { border-bottom: none; }
    .rank-row:hover { background: var(--bg-surface); border-radius: 6px; padding-left: 4px; }
    .rank-num  { font-size: 11px; font-weight: 700; color: var(--text-muted); width: 20px; flex-shrink: 0; }
    .rank-name { font-size: 12px; font-weight: 600; color: var(--text-primary); min-width: 85px; flex-shrink: 0; }
    .rank-bar-wrap { flex: 1; height: 5px; background: var(--border); border-radius: 99px; overflow: hidden; }
    .rank-bar-fill { height: 100%; border-radius: 99px; transition: width 0.5s ease; }
    .rank-val  { font-size: 13px; font-weight: 800; min-width: 36px; text-align: right; flex-shrink: 0; }
    .rank-region { font-size: 10px; color: var(--text-muted); min-width: 70px; flex-shrink: 0; }

    /* ══════════════════════════════════════════════════════════════
       ALERTS
       ══════════════════════════════════════════════════════════════ */
    .alert-item {
        padding: 10px 12px 10px 14px;
        border-left: 3px solid;
        border-radius: 0 8px 8px 0;
        margin-bottom: 8px;
        background: var(--bg-surface);
        transition: transform var(--ease);
        cursor: default;
    }
    .alert-item:hover { transform: translateX(2px); }
    .alert-item:last-child { margin-bottom: 0; }
    .alert-badge {
        font-size: 9px; font-weight: 700;
        padding: 2px 7px; border-radius: 99px;
        letter-spacing: 0.06em;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    .alert-title { font-size: 12px; font-weight: 600; color: var(--text-primary); margin: 5px 0 2px; }
    .alert-desc  { font-size: 11px; color: var(--text-secondary); line-height: 1.5; }

    /* ══════════════════════════════════════════════════════════════
       FORECAST CARDS
       ══════════════════════════════════════════════════════════════ */
    .forecast-card {
        flex: 1;
        text-align: center;
        padding: 10px 6px;
        border-radius: 10px;
        border: 1px solid;
        transition: transform var(--ease), box-shadow var(--ease);
        cursor: default;
    }
    .forecast-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }
    .forecast-day  { font-size: 9px; font-weight: 800; letter-spacing: 0.06em; margin-bottom: 6px; }
    .forecast-aqi  { font-size: 20px; font-weight: 800; line-height: 1; margin: 4px 0; }
    .forecast-lbl  { font-size: 8px; font-weight: 600; margin-top: 3px; }
    .forecast-conf { font-size: 9px; color: var(--text-muted); margin-top: 2px; }
    
    /* Correction lisibilité AQI modéré en mode clair */
    [data-theme="light"] .aqi-moderate {
        background: rgba(201, 119, 0, 0.10) !important;
        color: #b85c00 !important;
        border-color: rgba(201, 119, 0, 0.30) !important;
    }
    [data-theme="light"] .forecast-card[style*="#ffee58"],
    [data-theme="light"] .forecast-card[style*="rgba(255,238,88"] {
        border-color: #c27700 !important;
    }

    /* ══════════════════════════════════════════════════════════════
       FOOTER
       ══════════════════════════════════════════════════════════════ */
    #app-footer {
        padding: 12px 20px;
        border-top: 1px solid var(--border);
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 8px;
        font-size: 10px;
        color: var(--text-muted);
        background: var(--bg-surface);
        margin-top: 24px;
    }
    .footer-sources a { color: var(--cyan); text-decoration: none; margin-right: 8px; }
    .footer-sources a:hover { text-decoration: underline; }

    /* ══════════════════════════════════════════════════════════════
    DROPDOWN OVERRIDES — Adaptation au thème (clair/sombre)
    ══════════════════════════════════════════════════════════════ */
    
    /* Contrôle principal du dropdown */
    .ac-dropdown .Select-control,
    .Select-control {
        background: var(--bg-input) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        min-height: 38px !important;
        box-shadow: none !important;
        transition: all 0.2s ease !important;
    }

    .ac-dropdown .Select-control:hover,
    .Select-control:hover {
        border-color: var(--border-hover) !important;
    }

    /* Contrôle en focus */
    .ac-dropdown.is-focused .Select-control,
    .is-focused .Select-control {
        border-color: var(--border-focus) !important;
        box-shadow: 0 0 0 2px var(--cyan-dim) !important;
    }

    /* Valeur sélectionnée */
    .ac-dropdown .Select-value-label,
    .Select-value-label {
        color: var(--text-primary) !important;
        font-size: 13px !important;
        font-weight: 500 !important;
    }

    /* Placeholder */
    .ac-dropdown .Select-placeholder,
    .Select-placeholder {
        color: var(--text-muted) !important;
        font-size: 13px !important;
    }

    /* Flèche du dropdown */
    .ac-dropdown .Select-arrow,
    .Select-arrow {
        border-top-color: var(--text-secondary) !important;
    }

    /* Menu déroulant (la liste qui s'ouvre) */
    .ac-dropdown .Select-menu-outer,
    .Select-menu-outer {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        box-shadow: var(--shadow-lg) !important;
        overflow: hidden !important;
        z-index: 1050 !important;
    }

    /* Options dans le menu */
    .ac-dropdown .Select-option,
    .Select-option {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        font-size: 13px !important;
        padding: 10px 14px !important;
        transition: background 0.2s ease !important;
    }

    /* Option survolée */
    .ac-dropdown .Select-option.is-focused,
    .Select-option.is-focused {
        background: var(--bg-surface) !important;
        color: var(--text-primary) !important;
    }

    /* Option sélectionnée */
    .ac-dropdown .Select-option.is-selected,
    .Select-option.is-selected {
        background: var(--cyan-dim) !important;
        color: var(--cyan) !important;
    }

    /* ========== BARRE DE FILTRES SPÉCIFIQUE ========== */
    #filter-bar .ac-dropdown .Select-control,
    #filter-bar .Select-control {
        background: var(--bg-input) !important;
        border-color: var(--border) !important;
    }

    #filter-bar .ac-dropdown .Select-value-label,
    #filter-bar .Select-value-label {
        color: var(--text-primary) !important;
    }

    #filter-bar .ac-dropdown .Select-menu-outer,
    #filter-bar .Select-menu-outer {
        background: var(--bg-card) !important;
        border-color: var(--border) !important;
    }

    #filter-bar .ac-dropdown .Select-option,
    #filter-bar .Select-option {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
    }

    #filter-bar .ac-dropdown .Select-option.is-focused,
    #filter-bar .Select-option.is-focused {
        background: var(--bg-surface) !important;
    }

    #filter-bar .ac-dropdown .Select-option.is-selected,
    #filter-bar .Select-option.is-selected {
        background: var(--cyan-dim) !important;
        color: var(--cyan) !important;
    }

    /* ========== GLOBAL DROPDOWN NUCLEAR OVERRIDE ========== */
    /* Garantit que TOUS les dropdowns (y compris alertes) respectent le thème */
    .Select-control,
    .ac-dropdown .Select-control,
    .VirtualizedSelectFocusedOption,
    .VirtualizedSelectSelectedOption,
    .VirtualizedSelectOption,
    .Select-menu-outer,
    .Select-menu,
    .Select-option,
    div[class*="Select-control"],
    div[class*="Select-menu"] {
        background-color: var(--bg-input) !important;
        background: var(--bg-input) !important;
        color: var(--text-primary) !important;
    }

    .Select-menu-outer,
    div[class*="Select-menu-outer"] {
        background-color: var(--bg-card) !important;
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        box-shadow: 0 8px 32px rgba(0,0,0,0.5) !important;
        z-index: 9999 !important;
        position: absolute !important;
    }

    .Select-option {
        background-color: var(--bg-card) !important;
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
    }

    .Select-option:hover,
    .Select-option.is-focused {
        background-color: var(--bg-surface) !important;
        background: var(--bg-surface) !important;
    }

    .Select-option.is-selected {
        background-color: var(--cyan-dim) !important;
        background: var(--cyan-dim) !important;
        color: var(--cyan) !important;
    }

    .Select-value-label,
    .Select-placeholder {
        color: var(--text-primary) !important;
    }

    .Select-placeholder {
        color: var(--text-muted) !important;
    }

    /* Prevent white flash on open */
    .Select.is-open .Select-control {
        background-color: var(--bg-input) !important;
        border-color: var(--border-focus) !important;
    }

    /* ========== INPUTS DATE ========== */
    .DateInput_input,
    .DateRangePickerInput {
        background: var(--bg-input) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        font-family: 'Inter', sans-serif !important;
    }

    .DateInput_input:focus,
    .DateRangePickerInput:focus {
        border-color: var(--border-focus) !important;
        box-shadow: 0 0 0 2px var(--cyan-dim) !important;
    }

    .DateInput_input__focused {
        border-color: var(--border-focus) !important;
    }

    /* Calendrier dropdown */
    .DateRangePickerPicker,
    .SingleDatePickerPicker {
        background: var(--bg-card) !important;
        border-color: var(--border) !important;
    }

    /* ========== AUTRES INPUTS DANS LA FILTER BAR ========== */
    #filter-bar input {
        background: var(--bg-input) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
    }

    #filter-bar input:focus {
        border-color: var(--border-focus) !important;
        box-shadow: 0 0 0 2px var(--cyan-dim) !important;
    }

    /* ══════════════════════════════════════════════════════════════
       DARK / LIGHT MODE — textes Plotly & éléments graphiques
       ══════════════════════════════════════════════════════════════ */
    /* Axes, légendes, titres Plotly en dark mode */
    [data-theme="dark"] .gtitle,
    [data-theme="dark"] .xtitle,
    [data-theme="dark"] .ytitle,
    [data-theme="dark"] .legendtext,
    [data-theme="dark"] .annotation-text,
    [data-theme="dark"] .g-gtitle text,
    [data-theme="dark"] .g-xtitle text,
    [data-theme="dark"] .g-ytitle text,
    [data-theme="dark"] .js-plotly-plot .plotly .xtick text,
    [data-theme="dark"] .js-plotly-plot .plotly .ytick text,
    [data-theme="dark"] .js-plotly-plot .plotly .legend text,
    [data-theme="dark"] .js-plotly-plot .plotly text {
        fill: #e8f0fe !important;
        color: #e8f0fe !important;
    }
    /* Même chose en light mode */
    [data-theme="light"] .js-plotly-plot .plotly .xtick text,
    [data-theme="light"] .js-plotly-plot .plotly .ytick text,
    [data-theme="light"] .js-plotly-plot .plotly .legend text,
    [data-theme="light"] .js-plotly-plot .plotly text {
        fill: #0f1f35 !important;
        color: #0f1f35 !important;
    }

    /* Popup Leaflet — fond sombre en dark mode */
    [data-theme="dark"] .leaflet-popup-content-wrapper {
        background: #111e35 !important;
        color: #e8f0fe !important;
        border: 1px solid #1e3058 !important;
    }
    [data-theme="dark"] .leaflet-popup-tip {
        background: #111e35 !important;
    }
    [data-theme="dark"] .leaflet-popup-content {
        color: #e8f0fe !important;
    }
    [data-theme="light"] .leaflet-popup-content-wrapper {
        background: #ffffff !important;
        color: #0f1f35 !important;
        border: 1px solid #c8d8ea !important;
    }

    /* ══════════════════════════════════════════════════════════════
       AIREKA — SYSTÈME DE LOADERS PROFESSIONNEL
       ══════════════════════════════════════════════════════════════ */

    @keyframes _ae-cw  { to { transform: rotate(360deg); } }
    @keyframes _ae-ccw { to { transform: rotate(-360deg); } }
    @keyframes _ae-glow {
        0%,100% { box-shadow: 0 0 0 0 #00d4ff00; }
        50%     { box-shadow: 0 0 22px 6px #00d4ff20, 0 0 40px 10px #00d4ff08; }
    }
    @keyframes _ae-blink {
        0%,80%,100% { opacity: 0.15; transform: scale(0.65); }
        40%         { opacity: 1;    transform: scale(1);    }
    }
    @keyframes _ae-shimmer {
        0%   { background-position: -600px 0; }
        100% { background-position:  600px 0; }
    }
    @keyframes _ae-fadein {
        from { opacity: 0; transform: translateY(6px); }
        to   { opacity: 1; transform: translateY(0); }
    }

    /* ── Loader centré (tab content, sections lourdes) ── */
    .ae-loader {
        display: flex; flex-direction: column;
        align-items: center; justify-content: center;
        gap: 16px; padding: 48px 24px;
        animation: _ae-fadein 0.25s ease;
    }
    .ae-loader-rings {
        position: relative; width: 60px; height: 60px;
        animation: _ae-glow 2.4s ease-in-out infinite;
    }
    .ae-loader-rings .r1 {
        position: absolute; inset: 0; border-radius: 50%;
        border: 3px solid rgba(0,212,255,0.1);
        border-top-color: #00d4ff; border-right-color: rgba(0,212,255,0.55);
        animation: _ae-cw 1s cubic-bezier(0.4,0,0.6,1) infinite;
    }
    .ae-loader-rings .r2 {
        position: absolute; inset: 10px; border-radius: 50%;
        border: 2px solid rgba(168,85,247,0.1);
        border-top-color: #a855f7; border-left-color: rgba(168,85,247,0.55);
        animation: _ae-ccw 0.65s linear infinite;
    }
    .ae-loader-rings .r3 {
        position: absolute; inset: 22px; border-radius: 50%;
        background: radial-gradient(circle, rgba(0,212,255,0.12), transparent 70%);
        animation: _ae-glow 1.6s ease-in-out infinite;
    }
    .ae-loader-label {
        font-size: 11px; font-weight: 700; letter-spacing: 0.12em;
        text-transform: uppercase; color: var(--text-secondary);
    }
    .ae-dots span {
        display: inline-block; width: 5px; height: 5px;
        border-radius: 50%; background: #00d4ff; margin: 0 3px;
        animation: _ae-blink 1.4s ease-in-out infinite;
    }
    .ae-dots span:nth-child(2) { animation-delay: 0.22s; background: #7c3aed; }
    .ae-dots span:nth-child(3) { animation-delay: 0.44s; background: #00e676; }

    /* ── Loader inline (formulaires, boutons) ── */
    .ae-loader-inline {
        display: flex; align-items: center; gap: 10px;
        padding: 10px 18px; border-radius: 10px;
        background: rgba(0,212,255,0.05);
        border: 1px solid rgba(0,212,255,0.18);
        margin-top: 10px;
        animation: _ae-fadein 0.2s ease;
    }
    .ae-loader-inline.green {
        background: rgba(22,163,74,0.06);
        border-color: rgba(22,163,74,0.22);
    }
    .ae-loader-inline .ring-sm {
        width: 20px; height: 20px; flex-shrink: 0; border-radius: 50%;
        border: 2px solid rgba(0,212,255,0.15);
        border-top-color: #00d4ff;
        animation: _ae-cw 0.75s linear infinite;
    }
    .ae-loader-inline.green .ring-sm {
        border-color: rgba(22,163,74,0.15);
        border-top-color: #16a34a;
    }
    .ae-loader-inline .msg {
        font-size: 12px; font-weight: 500; color: var(--text-secondary);
        font-family: 'DM Sans', sans-serif;
    }

    /* ── Shimmer squelette (placeholders de contenu) ── */
    .ae-shimmer {
        background: linear-gradient(90deg,
            var(--bg-surface) 25%,
            rgba(255,255,255,0.045) 50%,
            var(--bg-surface) 75%);
        background-size: 600px 100%;
        animation: _ae-shimmer 1.5s ease-in-out infinite;
        border-radius: 10px; min-height: 80px;
    }

    /* Spinner animation (legacy, conservé pour compatibilité) */
    @keyframes spin { to { transform: rotate(360deg); } }

    /* ══════════════════════════════════════════════════════════════
       RESPONSIVE MOBILE (≤768px)
       ══════════════════════════════════════════════════════════════ */
    @media (max-width: 768px) {
        #main-content { padding: 10px 12px; }
        #filter-bar {
            flex-direction: column;
            align-items: stretch;
            gap: 10px;
            padding: 10px 12px;
        }
        #filter-bar .ac-dropdown,
        #filter-bar .Select-control { min-width: unset !important; width: 100% !important; }
        .filter-stats-row { display: none; }
        .kpi-grid-6 { grid-template-columns: repeat(2, 1fr) !important; }
        .kpi-grid-5 { grid-template-columns: repeat(2, 1fr) !important; }
        .kpi-grid-4 { grid-template-columns: repeat(2, 1fr) !important; }
        .kpi-grid-3 { grid-template-columns: repeat(2, 1fr) !important; }
        .grid-12    { grid-template-columns: 1fr !important; }
        .col-7, .col-5, .col-8, .col-4, .col-6, .col-3 { grid-column: span 12 !important; }
        .row > [class*="col-"] { flex: 0 0 100% !important; max-width: 100% !important; }
        .dash-graph { min-width: 0 !important; }
        .js-plotly-plot, .plotly { width: 100% !important; overflow: hidden; }
    }
    @media (max-width: 480px) {
        .nav-tab-btn { padding: 5px 8px; font-size: 10px; }
        #main-content { padding: 8px 10px; }
        .kpi-grid-6, .kpi-grid-5 { grid-template-columns: 1fr 1fr !important; gap: 8px !important; }
        .card { border-radius: 10px !important; }
        .card-body { padding: 10px !important; }
    }
    @media (min-width: 769px) and (max-width: 1024px) {
        .kpi-grid-6 { grid-template-columns: repeat(3, 1fr) !important; }
        .nav-tab-btn span { display: inline; }
    }
    </style>
</head>
<body>
    {%app_entry%}
    <footer>{%config%}{%scripts%}{%renderer%}</footer>

    <!-- JS Animations & Thème -->
    <script>
    // Applique le thème sauvegardé avant tout rendu (évite le flash)
    (function() {
        try {
            var th = localStorage.getItem('aircam-theme') || 'dark';
            document.documentElement.setAttribute('data-theme', th);
        } catch(e) {}
    })();

    // Gestion du bouton thème (côté client, sans callback Dash)
    document.addEventListener('click', function(e) {
        var btn = e.target.closest('#btn-theme');
        if (!btn) return;
        var current = document.documentElement.getAttribute('data-theme') || 'dark';
        var next = current === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        try { localStorage.setItem('aircam-theme', next); } catch(e2) {}
        // Mettre à jour l'icône
        var icon = document.getElementById('theme-icon');
        if (icon) {
            icon.className = next === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
        }
    });

    // ── Traductions client-side (changement de langue instantané) ────────────
    window._aireka_i18n = {
        fr: {
            tab_today:"Aujourd'hui", tab_mycity:"Ma ville", tab_health:"Santé",
            tab_alerts:"Alertes", tab_about:"Nous", tab_dashboard:"Tableau de bord",
            tab_analysis:"Tendances & Comparaison", tab_policies:"Politiques",
            tab_stats:"Statistiques", tab_models:"Modèles ML", tab_simulation:"Simulation",
            tab_api:"API Export", logout:"Déconnexion", live:"TEMPS RÉEL",
            evolution_7d:"ÉVOLUTION 7 DERNIERS JOURS", seasonality:"SAISONNALITÉ : AQI MOYEN PAR MOIS",
            forecast_7d:"PRÉVISIONS 7 JOURS", city_comparison:"COMPARAISON ENTRE DEUX VILLES",
            city1_label:"Ville 1", city2_label:"Ville 2"
        },
        en: {
            tab_today:"Today", tab_mycity:"My City", tab_health:"Health",
            tab_alerts:"Alerts", tab_about:"Us", tab_dashboard:"Dashboard",
            tab_analysis:"Trends & Comparison", tab_policies:"Policies",
            tab_stats:"Statistics", tab_models:"ML Models", tab_simulation:"Simulation",
            tab_api:"API Export", logout:"Log out", live:"LIVE",
            evolution_7d:"LAST 7 DAYS EVOLUTION", seasonality:"SEASONALITY : AVG AQI BY MONTH",
            forecast_7d:"7-DAY FORECAST", city_comparison:"COMPARISON BETWEEN TWO CITIES",
            city1_label:"City 1", city2_label:"City 2"
        }
    };
    function _applyLang(lang) {
        var tr = window._aireka_i18n[lang] || window._aireka_i18n.fr;
        document.querySelectorAll('[data-i18n]').forEach(function(el) {
            var k = el.getAttribute('data-i18n');
            if (tr[k] !== undefined) el.textContent = tr[k];
        });
        document.querySelectorAll('[data-i18n-fr]').forEach(function(el) {
            var v = el.getAttribute('data-i18n-' + lang) || el.getAttribute('data-i18n-fr');
            if (v) el.textContent = v;
        });
        var btnLang = document.getElementById('btn-lang');
        if (btnLang) btnLang.textContent = lang === 'fr' ? 'EN' : 'FR';
        try { localStorage.setItem('aircam-lang', lang); } catch(e) {}
    }
    // Click handler langue (instantané, avant le callback Python)
    document.addEventListener('click', function(e) {
        var btn = e.target.closest('#btn-lang');
        if (!btn) return;
        try {
            var cur = localStorage.getItem('aircam-lang') || 'fr';
            _applyLang(cur === 'fr' ? 'en' : 'fr');
        } catch(e) {}
    });
    // Ré-appliquer la langue après chaque re-render Dash
    var _langTimer = null;
    var langObserver = new MutationObserver(function() {
        clearTimeout(_langTimer);
        _langTimer = setTimeout(function() {
            try {
                var lg = localStorage.getItem('aircam-lang') || 'fr';
                if (lg !== 'fr') _applyLang(lg);
            } catch(e) {}
        }, 50);
    });
    langObserver.observe(document.getElementById('react-entry-point') || document.body,
        { childList: true, subtree: true });

    // Active-tab highlighting via JS (persistant même après re-render Dash)
    function applyActiveTabClass() {
        var activeTab = window._aircamActiveTab;
        document.querySelectorAll('.nav-tab-btn').forEach(function(btn) {
            btn.classList.remove('active');
        });
        if (!activeTab) {
            // Marquer le premier onglet actif par défaut
            var firstBtn = document.querySelector('.nav-tab-btn');
            if (firstBtn) firstBtn.classList.add('active');
            return;
        }
        document.querySelectorAll('.nav-tab-btn').forEach(function(btn) {
            try {
                var idAttr = btn.getAttribute('id') || '';
                if (idAttr.includes('"index":"' + activeTab + '"') || idAttr.includes('"index": "' + activeTab + '"')) {
                    btn.classList.add('active');
                }
            } catch(e) {}
        });
    }

document.addEventListener('click', function(e) {
        var btn = e.target.closest('.nav-tab-btn');
        if (!btn) return;
        // Stocker l'onglet actif
        try {
            var idAttr = btn.getAttribute('id') || '';
            var match = idAttr.match(/"index"\\s*:\\s*"([^"]+)"/);
            if (match) {
                window._aircamActiveTab = match[1];
                try { localStorage.setItem('aircam-active-tab', match[1]); } catch(e2) {}
            }
        } catch(e) {}
        document.querySelectorAll('.nav-tab-btn').forEach(function(b) {
            b.classList.remove('active');
        });
        btn.classList.add('active');
    });

    // Ré-appliquer après chaque re-render Dash (MutationObserver)
    var tabObserver = new MutationObserver(function() {
        if (!window._aircamActiveTab) {
            try { window._aircamActiveTab = localStorage.getItem('aircam-active-tab'); } catch(e) {}
        }
        applyActiveTabClass();
    });
    tabObserver.observe(document.getElementById('react-entry-point') || document.body, {
        childList: true, subtree: true
    });

    // Horloge temps réel
    function updateClock() {
        var el = document.getElementById('header-clock');
        if (!el) return;
        var now = new Date();
        var pad = function(n) { return n < 10 ? '0' + n : n; };
        el.textContent = pad(now.getDate()) + '/' + pad(now.getMonth()+1) + '/' + now.getFullYear()
            + '  ' + pad(now.getHours()) + ':' + pad(now.getMinutes()) + ' WAT';
    }
    setInterval(updateClock, 1000);
    updateClock();

    // Cacher le chatbot sur la page de connexion via class sur body
    function checkAndHideChatbot() {
        var loginWrapper = document.getElementById('login-wrapper');
        if (loginWrapper) {
            document.body.classList.add('on-login-page');
        } else {
            document.body.classList.remove('on-login-page');
        }
    }
    // Observer pour détecter les changements de page
    var chatbotObserver = new MutationObserver(checkAndHideChatbot);
    chatbotObserver.observe(document.body, { childList: true, subtree: false });
    setInterval(checkAndHideChatbot, 300);
    checkAndHideChatbot();

    // ── Notification installation APK (4s après connexion) ──
    var _apkShown = false;
    var _apkTimer = null;
    function tryShowApkNotif() {
        if (_apkShown) return;
        var notif = document.getElementById('apk-install-notif');
        if (!notif) return;
        var onLogin = !!document.getElementById('login-wrapper');
        if (!onLogin) {
            if (!_apkTimer) {
                _apkTimer = setTimeout(function() {
                    var n = document.getElementById('apk-install-notif');
                    if (n && !_apkShown) { n.style.display = 'flex'; _apkShown = true; }
                }, 4000);
            }
        } else {
            if (_apkTimer) { clearTimeout(_apkTimer); _apkTimer = null; }
        }
    }
    var _apkObserver = new MutationObserver(tryShowApkNotif);
    _apkObserver.observe(document.body, { childList: true, subtree: true });
    setInterval(tryShowApkNotif, 1000);
    document.addEventListener('click', function(e) {
        if (e.target && (e.target.id === 'apk-notif-close' || e.target.closest && e.target.closest('#apk-notif-close'))) {
            var n = document.getElementById('apk-install-notif');
            if (n) n.style.display = 'none';
        }
    });
    </script>
</body>
</html>'''

# ─────────────────────────────────────────────
# HELPERS LAYOUT
# ─────────────────────────────────────────────
def fa(cls, **kwargs):
    return html.I(className=f"fas {cls}", **kwargs)

def section_hdr(icon_cls, text):
    return html.Div([fa(icon_cls, style={'fontSize': '11px'}), html.Span(text)], className='section-title')



# ─────────────────────────────────────────────

# ─────────────────────────────────────────────
# RANKING LIST
# ─────────────────────────────────────────────

# ─────────────────────────────────────────────
# CONTENU ONGLETS — dispatch (VERSION CORRIGÉE)
# ─────────────────────────────────────────────
def get_tab_content(tab_id, role, city, region, lang, theme='dark', user=None):
    """Dispatch les onglets selon le rôle de l'utilisateur."""
    cities_dyn = get_cities_data()
    user_city = (user or {}).get('city') if user else None

    # Résolution robuste : jamais None, jamais 'all' pour le display
    city_name = city if city and city != 'all' else None
    display_city = _resolve_city(city_name, user_city, cities_dyn)

    try:
        # Onglet À propos (commun à tous les rôles)
        if tab_id == 'about':
            from pages.about_page import create_about_page
            return create_about_page(display_city, lang, theme)

        # Onglets citoyen
        elif role == 'citizen':
            if tab_id == 'alerts':
                from pages.citizen.alerts import create_alerts_page
                return create_alerts_page(
                    display_city, lang, theme,
                    CITIES_DATA=CITIES_DATA,
                    aqi_color=aqi_color,
                    aqi_label=aqi_label,
                    t=t,
                    fa=fa,
                    REGIONS=REGIONS
                )
            else:
                from pages.citizen.pages import get_citizen_tab_content
                # Passer city (qui peut être None pour today) au lieu de display_city
                return get_citizen_tab_content(tab_id, city, lang, theme)

        # Onglets décideur
        elif role == 'decision':
            from pages.decision.pages import get_decision_tab_content
            # Passer city brut (pas display_city) : create_combined_page gère 'all'/None → vue nationale
            return get_decision_tab_content(tab_id, city, lang, theme)
            
        # Onglets chercheur
        elif role == 'researcher':
            from pages.researcher.pages import get_researcher_tab_content
            return get_researcher_tab_content(tab_id, display_city, lang, theme)

    except ImportError as e:
        print(f"[AirEka] Module non trouvé pour {tab_id}: {e}")
    except Exception as e:
        import traceback
        print(f'[AirEka] Erreur onglet {tab_id}: {e}\n{traceback.format_exc()}')

    # Fallback premium avec le thème
    return make_overview_fallback(display_city, lang, theme)







# ─────────────────────────────────────────────
# LAYOUT DASHBOARD
# ─────────────────────────────────────────────
def make_dashboard(user, lang='fr'):
    # Cacher la barre de filtres pour certains rôles et onglets
    # La barre sera gérée dynamiquement par un callback
    return html.Div([
        make_header(user, lang),
        html.Div([
            html.Div(id='filter-bar-container'),
            html.Div([
                html.Span(id='refresh-badge', style={
                    'fontSize': '10px', 'color': 'var(--text-muted)',
                    'display': 'block', 'textAlign': 'right',
                    'padding': '2px 8px 0',
                }),
            ]),
            dcc.Loading(
                id='loading-tab-content',
                target_components={'tab-content': 'children'},
                overlay_style={
                    'position': 'fixed',
                    'top': '0', 'left': '0', 'right': '0', 'bottom': '0',
                    'zIndex': '9998',
                    'background': 'rgba(8, 13, 24, 0.82)',
                    'backdropFilter': 'blur(6px)',
                    'WebkitBackdropFilter': 'blur(6px)',
                },
                custom_spinner=html.Div([
                    html.Div([
                        html.Div(className='r1'),
                        html.Div(className='r2'),
                        html.Div(className='r3'),
                    ], className='ae-loader-rings'),
                    html.Span('CHARGEMENT', className='ae-loader-label'),
                    html.Div([html.Span(), html.Span(), html.Span()],
                             className='ae-dots'),
                ], className='ae-loader', style={
                    'position': 'fixed',
                    'top': '50%', 'left': '50%',
                    'transform': 'translate(-50%, -50%)',
                    'zIndex': '9999', 'padding': '0',
                }),
                children=html.Div(id='tab-content', style={'minHeight': 'calc(100vh - 160px)'}),
            ),
        ], id='main-content', style={'minHeight': 'calc(100vh - 160px)'}),
        html.Div([
            html.Div([
                html.Span('Sources : '),
                html.A('Indabax-Hachaton 2026', href='#', style={'color':'var(--cyan)'}), ' · ',
                html.A('Deepstats Consulting', href='#', style={'color':'var(--cyan)'}), ' · ',
            ], className='footer-sources'),
            html.Span([fa('', style={'marginRight':'5px','color':'var(--cyan)'}), '© Tous droits reservés'], style={'color':'var(--text-muted)','fontSize':'10px'}),
            html.Span('© 2026 AirEka · IndabaX Cameroon', style={'color':'var(--text-muted)','fontSize':'10px'}),
        ], id='app-footer'),
    ], id='dashboard-wrapper')

def _initial_login_page():
    try:
        from pages.login_page import create_login_layout
        result = create_login_layout('dark')
        print("[AirEka] _initial_login_page OK")
        return result
    except Exception as e:
        import traceback
        print(f"[AirEka] _initial_login_page ERREUR: {e}")
        traceback.print_exc()
        return html.Div()

# ─────────────────────────────────────────────
# LAYOUT RACINE
# ─────────────────────────────────────────────
app.layout = html.Div([
    dcc.Location(id='url', refresh=False),
    dcc.Store(id='store-user', storage_type='session', data=None),
    dcc.Store(id='store-theme', data='dark', storage_type='local'),
    dcc.Store(id='store-lang', data='fr', storage_type='local'),
    dcc.Store(id='store-city', data='Yaoundé'),
    dcc.Store(id='store-region', data='all'),
    dcc.Store(id='store-selected-city', data='Yaoundé'),
    dcc.Store(id='store-refresh-ts', data=0),
    dcc.Store(id='store-lang-ts', data=0),
    dcc.Store(id='active-tab', data=None),
    dcc.Store(id='_theme-applied', data=None),
    dcc.Interval(id='auto-refresh', interval=10*60*1000, n_intervals=0),
    # Bannière statut API (visible uniquement si API indisponible au démarrage)
    _api_banner() or html.Div(),
    html.Div(id='page-content', children=_initial_login_page(),
             style={'position': 'relative', 'zIndex': '1', 'minHeight': '100vh'}),

    # ── Popup détail ville (flottant sur la carte) ──
    html.Div([
        html.Div([
            html.Div(id='city-modal-title', style={'flex': '1', 'minWidth': '0'}),
            html.Button('×', id='city-popup-close', n_clicks=0, style={
                'background': 'none', 'border': 'none', 'color': 'var(--text-muted)',
                'fontSize': '20px', 'cursor': 'pointer', 'lineHeight': '1',
                'padding': '0 2px', 'flexShrink': '0',
            }),
        ], style={
            'display': 'flex', 'alignItems': 'flex-start', 'justifyContent': 'space-between',
            'gap': '8px', 'marginBottom': '12px',
            'paddingBottom': '10px', 'borderBottom': '1px solid var(--border)',
        }),
        html.Div(id='city-modal-body'),
    ], id='city-map-popup', style={'display': 'none'}),

    # ── Notification installation APK ──
    html.Div([
        html.Img(src='/assets/AirEka.jpeg', style={
            'width': '46px', 'height': '46px', 'borderRadius': '10px',
            'objectFit': 'cover', 'flexShrink': '0',
            'border': '2px solid rgba(0,212,255,0.3)',
        }),
        html.Div([
            html.Div("Installer l'app AirEka", style={
                'fontWeight': '700', 'fontSize': '13px',
                'color': 'var(--text-primary)', 'lineHeight': '1.3',
            }),
            html.Div("Disponible sur Android : accès rapide à la qualité de l'air", style={
                'fontSize': '11px', 'color': 'var(--text-secondary)',
                'marginTop': '3px', 'lineHeight': '1.4',
            }),
        ], style={'flex': '1', 'minWidth': '0'}),
        html.A([
            html.I(className='fas fa-download', style={'marginRight': '6px', 'fontSize': '11px'}),
            "Installer",
        ], href='/assets/AirEka.apk', download='AirEka.apk', style={
            'background': 'linear-gradient(135deg, #00a86b 0%, #0084cc 100%)',
            'color': '#fff', 'fontSize': '11px', 'fontWeight': '700',
            'padding': '7px 14px', 'borderRadius': '8px',
            'textDecoration': 'none', 'flexShrink': '0',
            'display': 'flex', 'alignItems': 'center',
            'whiteSpace': 'nowrap',
        }),
        html.Button('×', id='apk-notif-close', style={
            'background': 'none', 'border': 'none',
            'color': 'var(--text-muted)', 'cursor': 'pointer',
            'fontSize': '18px', 'lineHeight': '1', 'padding': '0 2px',
            'flexShrink': '0',
        }),
    ], id='apk-install-notif', style={'display': 'none'}),

    # ============= CHATBOT FLOATING GLOBAL =============
    html.Div([
        # Bouton flottant
        html.Button(
            [
                html.I(className="fas fa-robot", style={'fontSize': '22px'}),
                html.Span("AirEka AI", style={'marginLeft': '10px', 'fontSize': '13px', 'fontWeight': '600'})
            ],
            id='chatbot-fab',
            n_clicks=0,
            style={
                'position': 'fixed', 'bottom': '24px', 'right': '24px',
                'background': 'linear-gradient(135deg, #00d4ff, #0084cc)',
                'border': 'none', 'borderRadius': '48px', 'padding': '12px 24px',
                'color': 'white', 'cursor': 'pointer', 'zIndex': '1000',
                'boxShadow': '0 4px 20px rgba(0,212,255,0.4)',
                'display': 'flex', 'alignItems': 'center', 'gap': '8px',
                'fontFamily': 'Inter', 'fontWeight': '600', 'backdropFilter': 'blur(4px)',
                'transition': 'transform 0.2s, box-shadow 0.2s'
            },
            title="Posez une question à l'assistant AirEka"
        ),
        
        # Panneau de chat (caché par défaut)
        html.Div(
            id='chatbot-panel',
            style={
                'position': 'fixed', 'bottom': '90px', 'right': '24px',
                'width': '360px', 'maxWidth': 'calc(100vw - 48px)',
                'background': 'var(--bg-card)', 'borderRadius': '24px',
                'border': f'1px solid var(--border)', 'boxShadow': 'var(--shadow-lg)',
                'zIndex': '1001', 'overflow': 'hidden', 'display': 'none',
                'backdropFilter': 'blur(8px)'
            },
            children=[
                # En-tête du chat
                html.Div([
                    html.Div([
                        html.I(className="fas fa-robot", style={'color': '#00d4ff', 'fontSize': '20px'}),
                        html.Span("AirEka Assistant", style={'fontWeight': '700', 'marginLeft': '12px', 'fontSize': '16px'})
                    ], style={'display': 'flex', 'alignItems': 'center'}),
                    html.Div([
                        html.Span("●", style={'color': '#00e676', 'fontSize': '10px', 'marginRight': '8px'}),
                        html.Span("En ligne", style={'fontSize': '11px', 'color': 'var(--text-secondary)'}),
                        html.Button(
                            html.I(className="fas fa-times", style={'fontSize': '14px'}),
                            id='chatbot-close',
                            style={
                                'background': 'none', 'border': 'none', 'color': 'var(--text-secondary)',
                                'cursor': 'pointer', 'marginLeft': '12px', 'padding': '4px',
                                'borderRadius': '50%', 'transition': 'background 0.2s'
                            },
                            n_clicks=0
                        )
                    ], style={'display': 'flex', 'alignItems': 'center'})
                ], style={
                    'display': 'flex', 'justifyContent': 'space-between', 'alignItems': 'center',
                    'padding': '14px 18px', 'borderBottom': f'1px solid var(--border)',
                    'background': 'var(--bg-surface)'
                }),
                
                # Zone des messages
                html.Div(
                    id='chatbot-messages',
                    style={
                        'height': '380px', 'overflowY': 'auto', 'padding': '16px',
                        'display': 'flex', 'flexDirection': 'column', 'gap': '12px'
                    },
                    children=[
                        # Message de bienvenue
                        html.Div([
                            html.Div([
                                html.I(className="fas fa-robot", style={'color': '#00d4ff', 'fontSize': '12px', 'marginRight': '6px'}),
                                html.Span("Assistant", style={'fontSize': '10px', 'color': 'var(--text-secondary)'})
                            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '4px'}),
                            html.Div(
                                t('chatbot_greeting', 'fr'),
                                style={
                                    'fontSize': '12px', 'color': 'var(--text-primary)',
                                    'padding': '10px 12px', 'background': 'var(--bg-surface)',
                                    'borderRadius': '12px', 'lineHeight': '1.5'
                                }
                            )
                        ], style={'display': 'flex', 'flexDirection': 'column', 'alignItems': 'flex-start'}),
                    ]
                ),
                
                # Zone de saisie
                html.Div([
                    dcc.Input(
                        id='chatbot-input',
                        type='text',
                        placeholder="Posez une question...",
                        debounce=False,
                        style={
                            'flex': '1', 'minWidth': '0', 'width': '100%',
                            'padding': '12px 14px', 'borderRadius': '24px',
                            'border': f'1px solid var(--border)', 'background': 'var(--bg-input)',
                            'color': 'var(--text-primary)', 'fontSize': '13px', 'outline': 'none',
                            'fontFamily': 'Inter', 'overflow': 'hidden', 'textOverflow': 'ellipsis'
                        }
                    ),
                    html.Button(
                        html.I(className="fas fa-paper-plane", style={'fontSize': '16px'}),
                        id='chatbot-send',
                        style={
                            'marginLeft': '10px', 'padding': '12px 16px', 'borderRadius': '40px',
                            'border': 'none', 'background': 'linear-gradient(135deg, #00d4ff, #0084cc)',
                            'color': 'white', 'cursor': 'pointer', 'transition': 'transform 0.1s'
                        },
                        n_clicks=0
                    )
                ], style={'display': 'flex', 'gap': '10px', 'padding': '16px', 'borderTop': f'1px solid var(--border)'}),
                
                # Indicateur de frappe (caché)
                html.Div(
                    id='chatbot-typing',
                    style={'display': 'none', 'padding': '8px 16px', 'fontSize': '11px', 'color': 'var(--text-muted)'},
                    children=[html.I(className="fas fa-ellipsis-h", style={'marginRight': '6px'}), "L'assistant écrit..."]
                )
            ]
        )
    ], id='chatbot-global'),
    dcc.Store(id='chatbot-history', data=[]),

    # Bouton flottant téléchargement méthodologie (caché jusqu'à connexion)
    html.A(
        [
            html.I(className="fas fa-file-pdf", style={'fontSize': '18px'}),
            html.Span("Méthodologie", style={
                'maxWidth': '0', 'overflow': 'hidden', 'whiteSpace': 'nowrap',
                'transition': 'max-width 0.3s ease, margin 0.3s ease',
                'marginLeft': '0', 'fontSize': '12px', 'fontWeight': '600',
            }, id='pdf-btn-label'),
        ],
        id='pdf-fab',
        href='/assets/methodologie_aireka.pdf',
        target='_blank',
        download='Méthodologie_AirEka.pdf',
        title="Télécharger la méthodologie AirEka",
        style={
            'display': 'none',
            'position': 'fixed', 'bottom': '90px', 'left': '24px',
            'alignItems': 'center',
            'background': 'linear-gradient(135deg, #ff1744, #c62828)',
            'color': 'white', 'borderRadius': '48px',
            'padding': '12px 16px', 'zIndex': '1000',
            'boxShadow': '0 4px 16px rgba(255,23,68,0.4)',
            'textDecoration': 'none', 'fontFamily': 'Inter',
            'transition': 'box-shadow 0.2s, transform 0.2s',
        },
        className='pdf-fab',
    ),
], id='root')

#────────────────────────────────────────────
# CALLBACKS
#────────────────────────────────────────────
# Note: le thème est géré par le JS inline (data-theme sur <html>).
# Le callback toggle_theme dans navigation.py met à jour store-theme pour persistence,
# mais ne déclenche plus render_tab (store-theme est passé en State).


# ═══════════════════════════════════════════════════════════════
# ENREGISTREMENT DES CALLBACKS (extraits dans callbacks/)
# ═══════════════════════════════════════════════════════════════
from callbacks.overview    import register_overview_callbacks
from callbacks.auth        import register_auth_callbacks
from callbacks.simulation  import register_simulation_callbacks
from callbacks.chatbot     import register_chatbot_callbacks
from callbacks.navigation  import register_navigation_callbacks
from callbacks.alerts_cb   import register_alerts_callbacks
from callbacks.export      import register_export_callbacks

register_overview_callbacks(app)
register_auth_callbacks(app)
register_simulation_callbacks(app)
register_chatbot_callbacks(app)
register_navigation_callbacks(app)
register_alerts_callbacks(app)
register_export_callbacks(app)

# Démarrer le scheduler email (mode serveur WSGI ou direct)
if _email_scheduler:
    try:
        _email_scheduler.start()
    except Exception as _se:
        print(f"[AirEka] Scheduler start échoué : {_se}")

if __name__ == '__main__':
    app.run(debug=False, host="0.0.0.0", port=7860)