"""
AirEka — Alerts widget dynamique.
Génère des alertes et recommandations en temps réel à partir des données villes.
"""

from dash import html
from collections import defaultdict


# ─────────────────────────────────────────────────────────────────────────────
# Seuils & mappings
# ─────────────────────────────────────────────────────────────────────────────
_WHO_PM25    = 25.0   # µg/m³ — limite journalière OMS
_WHO_PM10    = 50.0
_WHO_NO2     = 40.0
_WHO_SO2     = 20.0

def _aqi_level(aqi):
    """Retourne (label_fr, label_en, color, priority)."""
    if aqi > 200: return 'DANGEREUX',  'HAZARDOUS', '#b71c1c', 0
    if aqi > 150: return 'CRITIQUE',   'CRITICAL',  '#ff1744', 1
    if aqi > 100: return 'ÉLEVÉ',      'HIGH',      '#ff5722', 2
    if aqi > 50:  return 'MODÉRÉ',     'MODERATE',  '#ff9100', 3
    return               'BON',        'GOOD',      '#00e676', 4


def _fmt(cities, max_n=3):
    """'Ville1 (123), Ville2 (98)' depuis une liste de dicts."""
    return ', '.join(f"{c['city']} ({c.get('aqi', 0):.0f})" for c in cities[:max_n])


def _reco(aqi, en):
    """Recommandation santé adaptée au niveau d'AQI."""
    if aqi > 200:
        return (
            "Avoid all outdoor activity. FFP2 mask mandatory outdoors. Close windows."
            if en else
            "Évitez toute activité en extérieur. Masque FFP2 obligatoire dehors. Fermez les fenêtres."
        )
    if aqi > 150:
        return (
            "Sensitive groups must stay indoors. General public: avoid prolonged outdoor exposure."
            if en else
            "Groupes sensibles : restez en intérieur. Population générale : évitez l'exposition prolongée."
        )
    if aqi > 100:
        return (
            "Asthmatic, elderly, children: limit outdoor effort. Others: moderate outdoor activity."
            if en else
            "Asthmatiques, personnes âgées, enfants : limitez les efforts en extérieur. Masque conseillé."
        )
    if aqi > 50:
        return (
            "Acceptable quality. Sensitive groups may feel slight discomfort during prolonged activity."
            if en else
            "Qualité acceptable. Les groupes sensibles peuvent ressentir une légère gêne."
        )
    return (
        "Air quality is good. All outdoor activities are recommended."
        if en else
        "Bonne qualité de l'air. Toutes les activités en plein air sont recommandées."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Générateur d'alertes
# ─────────────────────────────────────────────────────────────────────────────
def _generate_alerts(cities_data, lang):
    en = (lang == 'en')
    alerts = []

    # ── 1. Pire ville : alerte critique ──────────────────────────────────────
    sorted_desc = sorted(cities_data, key=lambda c: -c.get('aqi', 0))
    worst = sorted_desc[0] if sorted_desc else None

    if worst:
        aqi = worst.get('aqi', 0)
        pm25 = worst.get('pm25', 0)
        lbl_fr, lbl_en, col, prio = _aqi_level(aqi)
        label = lbl_en if en else lbl_fr

        # Ratio vs OMS
        who_txt = ''
        if pm25 and pm25 > _WHO_PM25:
            ratio = pm25 / _WHO_PM25
            who_txt = (
                f" (PM2.5 {ratio:.1f}× WHO limit, {pm25:.0f} µg/m³)"
                if en else
                f" (PM2.5 {ratio:.1f}× seuil OMS, {pm25:.0f} µg/m³)"
            )

        # Polluant dominant
        dominant = 'AQI'
        if worst.get('pm25', 0) / _WHO_PM25 > worst.get('no2', 0) / _WHO_NO2:
            dominant = 'PM2.5'
        elif worst.get('no2', 0) > _WHO_NO2:
            dominant = 'NO₂'
        elif worst.get('so2', 0) > _WHO_SO2:
            dominant = 'SO₂'

        level_word = lbl_en.lower() if en else lbl_fr.lower()
        alerts.append({
            'level': label, 'color': col, 'icon': 'fa-triangle-exclamation',
            'title': (
                f"{dominant} {level_word} : {worst['city']} ({worst.get('region', '')})"
            ),
            'desc': f"AQI {aqi:.0f}{who_txt}. {_reco(aqi, en)}",
            'priority': prio
        })

    # ── 2. Autres villes à AQI > 100 (résumé) ────────────────────────────────
    high_cities = [c for c in sorted_desc[1:] if c.get('aqi', 0) > 100]
    if high_cities:
        # Grouper par région
        reg_map = defaultdict(list)
        for c in high_cities:
            reg_map[c.get('region', '?')].append(c)

        worst_reg = max(reg_map.items(), key=lambda x: sum(c['aqi'] for c in x[1]) / len(x[1]))
        reg_name, reg_cities = worst_reg
        sample = _fmt(sorted(reg_cities, key=lambda c: -c.get('aqi', 0)))
        avg_aqi = sum(c['aqi'] for c in reg_cities) / len(reg_cities)

        _, _, col, prio = _aqi_level(int(avg_aqi))
        lbl = ('HIGH' if en else 'ÉLEVÉ') if avg_aqi > 150 else ('MEDIUM' if en else 'MOYEN')

        alerts.append({
            'level': lbl, 'color': col, 'icon': 'fa-smog',
            'title': (
                f"{'Multiple cities affected' if en else 'Plusieurs villes touchées'} : {reg_name}"
            ),
            'desc': f"{sample}. {_reco(int(avg_aqi), en)}",
            'priority': prio + 0.5
        })

    # ── 3. Polluant spécifique : NO₂ ou SO₂ pic ──────────────────────────────
    no2_cities = sorted([c for c in cities_data if c.get('no2', 0) > _WHO_NO2 * 1.2],
                        key=lambda c: -c.get('no2', 0))
    if no2_cities and len(alerts) < 4:
        c = no2_cities[0]
        no2 = c.get('no2', 0)
        excess = no2 / _WHO_NO2
        alerts.append({
            'level': 'MOYEN' if not en else 'MEDIUM',
            'color': '#ff9100', 'icon': 'fa-car-burst',
            'title': (
                f"NO₂ {'spike' if en else 'pic'} : {c['city']} ({c.get('region', '')})"
            ),
            'desc': (
                f"NO₂ {no2:.0f} µg/m³ ({excess:.1f}× WHO limit). "
                f"{'Road traffic correlation. Sensitive groups: avoid rush hours.' if en else 'Corrélation trafic routier. Groupes sensibles : évitez les heures de pointe.'}"
            ),
            'priority': 2.5
        })

    # ── 4. Tendance hausse rapide ─────────────────────────────────────────────
    trending = sorted([c for c in cities_data if c.get('trend', 0) > 5],
                      key=lambda c: -c.get('trend', 0))
    if trending and len(alerts) < 4:
        c = trending[0]
        trend_val = c.get('trend', 0)
        alerts.append({
            'level': 'MOYEN' if not en else 'MEDIUM',
            'color': '#ffb300', 'icon': 'fa-arrow-trend-up',
            'title': (
                f"{'Rising trend' if en else 'Tendance hausse'} : {c['city']} (+{trend_val:.0f}%)"
            ),
            'desc': (
                f"AQI +{trend_val:.0f}% {'vs yesterday.' if en else 'vs hier.'} "
                + ('Worsening expected. Monitor air quality closely.'
                   if en else
                   "Dégradation attendue. Surveillez la qualité de l'air.")
            ),
            'priority': 3
        })

    # ── 5. Zone verte : régions propres ───────────────────────────────────────
    good_cities = sorted([c for c in cities_data if c.get('aqi', 100) < 50],
                         key=lambda c: c.get('aqi', 0))
    if good_cities and len(alerts) < 5:
        regions_seen = list(dict.fromkeys(c.get('region', '') for c in good_cities))[:2]
        reg_str = ' & '.join(regions_seen) if regions_seen else ''
        sample = _fmt(good_cities)
        alerts.append({
            'level': 'BON' if not en else 'GOOD',
            'color': '#00e676', 'icon': 'fa-leaf',
            'title': f"{'Green zone' if en else 'Zone verte'} : {reg_str}",
            'desc': (
                f"{sample}. "
                + ('Air quality good for all populations. Outdoor activities recommended.'
                   if en else
                   "Qualité de l'air bonne pour toutes les populations. Activités extérieures recommandées.")
            ),
            'priority': 4
        })

    # ── 6. Info générale si peu d'alertes ────────────────────────────────────
    if len(alerts) < 3:
        n = len(cities_data)
        avg = round(sum(c.get('aqi', 0) for c in cities_data) / n, 0) if n else 0
        n_critical = sum(1 for c in cities_data if c.get('aqi', 0) > 100)
        alerts.append({
            'level': 'INFO',
            'color': '#7a90b5', 'icon': 'fa-circle-info',
            'title': (
                f"{'National overview' if en else 'Vue nationale'} : {n} {'cities' if en else 'villes'} · AQI moy. {avg:.0f}"
            ),
            'desc': (
                f"{n_critical} {'cities above moderate threshold.' if en else 'villes au-dessus du seuil modéré.'} "
                f"{'Data updated in real time.' if en else 'Données mises à jour en temps réel.'}"
            ),
            'priority': 5
        })

    # Trier par priorité, limiter à 5
    return sorted(alerts, key=lambda a: a['priority'])[:5]


# ─────────────────────────────────────────────────────────────────────────────
# Rendu HTML
# ─────────────────────────────────────────────────────────────────────────────
def make_alerts(lang='fr', cities_data=None):
    """Retourne le html.Div des alertes dynamiques."""
    if cities_data is None:
        from utils.city import get_cities_data
        cities_data = get_cities_data()

    if not cities_data:
        return html.Div()

    alerts = _generate_alerts(cities_data, lang)
    items = []
    for a in alerts:
        col = a['color']
        items.append(html.Div([
            html.Span([
                html.I(className=f"fas {a['icon']}", style={'fontSize': '9px'}),
                html.Span(f" {a['level']}", style={'marginLeft': '3px'})
            ], className='alert-badge',
               style={'background': col + '1a', 'color': col,
                      'border': f'1px solid {col}40'}),
            html.P(a['title'], className='alert-title'),
            html.P(a['desc'],  className='alert-desc'),
        ], className='alert-item', style={'borderColor': col}))

    return html.Div(items)


def count_active_alerts(cities_data=None):
    """Nombre d'alertes actives (niveau CRITIQUE/ÉLEVÉ/MOYEN) — pour le badge."""
    if cities_data is None:
        from utils.city import get_cities_data
        cities_data = get_cities_data()
    if not cities_data:
        return 0
    alerts = _generate_alerts(cities_data, 'fr')
    return sum(1 for a in alerts if a['priority'] < 4)
