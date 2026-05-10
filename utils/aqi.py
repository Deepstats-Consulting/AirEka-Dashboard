"""
AirEka — Utilitaires AQI : couleurs, labels, icônes, badges, tendances.
Aucune dépendance vers les modules projet (sauf translations).
"""

from dash import html
from translations import t


def aqi_color(v):
    if v <= 50:   return '#00e676'
    if v <= 100:  return '#ffee58'
    if v <= 150:  return '#ff9100'
    if v <= 200:  return '#ff1744'
    if v <= 300:  return '#d500f9'
    return '#7c0000'


def aqi_bg(v):
    if v <= 50:   return 'rgba(0,230,118,0.12)'
    if v <= 100:  return 'rgba(255,238,88,0.12)'
    if v <= 150:  return 'rgba(255,145,0,0.12)'
    if v <= 200:  return 'rgba(255,23,68,0.12)'
    if v <= 300:  return 'rgba(213,0,249,0.12)'
    return 'rgba(124,0,0,0.12)'


def aqi_label(v, lang='fr'):
    if v <= 50:   return t('aqi_good', lang)
    if v <= 100:  return t('aqi_moderate', lang)
    if v <= 150:  return t('aqi_sensitive', lang)
    if v <= 200:  return t('aqi_bad', lang)
    if v <= 300:  return t('aqi_very_bad', lang)
    return t('aqi_hazardous', lang)


def aqi_icon(v):
    if v <= 50:   return 'fa-face-smile',      '#00e676'
    if v <= 100:  return 'fa-face-meh',         '#ffee58'
    if v <= 150:  return 'fa-face-frown-open',  '#ff9100'
    if v <= 200:  return 'fa-face-sad-tear',    '#ff1744'
    return          'fa-skull',                  '#d500f9'


def rgba_to_rgb(rgba_str):
    """Convertit une chaîne rgba en rgb valide pour Plotly."""
    if rgba_str.startswith('rgba'):
        parts = rgba_str.replace('rgba(', '').replace(')', '').split(',')
        return f'rgb({parts[0].strip()}, {parts[1].strip()}, {parts[2].strip()})'
    return rgba_str


def aqi_badge_el(aqi, lang='fr'):
    if aqi <= 50: css = 'aqi-good'
    elif aqi <= 100: css = 'aqi-moderate'
    elif aqi <= 150: css = 'aqi-sensitive'
    elif aqi <= 200: css = 'aqi-bad'
    else: css = 'aqi-very-bad'
    return html.Span(aqi_label(aqi, lang), className=f'aqi-badge {css}')


def trend_span(v):
    # fa() est inliné ici pour éviter l'import circulaire depuis app.py
    if v > 0:
        return html.Span(
            [html.I(className="fas fa-arrow-trend-up", style={'marginRight': '3px'}),
             f'+{abs(v):.1f}%'],
            style={'color': '#ff4d6d', 'fontSize': '11px', 'fontWeight': '600'}
        )
    if v < 0:
        return html.Span(
            [html.I(className="fas fa-arrow-trend-down", style={'marginRight': '3px'}),
             f'-{abs(v):.1f}%'],
            style={'color': 'var(--green)', 'fontSize': '11px', 'fontWeight': '600'}
        )
    return html.Span('stable', style={'color': 'var(--text-muted)', 'fontSize': '11px'})
