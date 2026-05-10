"""
AirEka — Leaflet map components (simple + dynamic with theme support).
"""

from dash import html
import dash_leaflet as dl
from utils.aqi import aqi_color, aqi_label
from utils.city import get_cities_data


def make_simple_map(city_name='Yaoundé'):
    """Crée une carte Leaflet simple mais fonctionnelle."""

    CITIES_DATA = get_cities_data()
    # Trouver la ville sélectionnée
    selected_city = next((c for c in CITIES_DATA if c['city'] == city_name), CITIES_DATA[0])

    # Créer les marqueurs pour toutes les villes
    markers = []
    for c in CITIES_DATA:
        col = aqi_color(c['aqi'])
        popup_html = html.Div([
            html.Strong(c['city'], style={'fontSize': '14px', 'color': col}),
            html.Br(),
            html.Span(f"AQI: {c['aqi']}", style={'fontWeight': 'bold'}),
            html.Br(),
            html.Span(aqi_label(c['aqi']), style={'fontSize': '11px'}),
        ], style={'minWidth': '120px', 'padding': '6px'})

        markers.append(dl.CircleMarker(
            center=[c['lat'], c['lon']],
            radius=max(6, min(18, c['aqi'] / 12)),
            color=col,
            fillColor=col,
            fillOpacity=0.7,
            weight=1.5,
            children=dl.Popup(popup_html)
        ))

    # Créer la carte
    map_component = dl.Map(
        children=[
            dl.TileLayer(url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
                         attribution='&copy; OpenStreetMap & CartoDB'),
            dl.LayerGroup(markers),
            dl.ScaleControl(position='bottomleft'),
        ],
        center=[5.5, 12.3],
        zoom=6,
        style={'height': '380px', 'width': '100%', 'borderRadius': '12px'},
    )

    return map_component


def create_dynamic_map(lang='fr', theme='dark'):
    """Crée une carte Leaflet en vue nationale.

    Le viewport (center/zoom) est mis à jour séparément par le callback
    update_map_viewport — les 40 marqueurs ne sont jamais reconstruits
    lors d'un changement de ville, ce qui évite les re-rendus coûteux.
    """

    CITIES_DATA = get_cities_data()
    tile_url = (
        "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        if theme == 'dark'
        else "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
    )

    markers = []
    for city in CITIES_DATA:
        aqi  = city['aqi']
        col  = aqi_color(aqi)
        lbl  = aqi_label(aqi, lang)
        trend     = city.get('trend', 0)
        trend_col = '#ff5722' if trend > 0 else '#00e676' if trend < 0 else '#7a90b5'
        trend_ico = 'fa-arrow-trend-up' if trend > 0 else ('fa-arrow-trend-down' if trend < 0 else 'fa-minus')
        sep_style = {'width': '1px', 'background': 'rgba(122,144,181,0.18)', 'margin': '0 2px'}
        lbl_style = {'fontSize': '9px', 'color': '#7a90b5', 'fontWeight': '700',
                     'textTransform': 'uppercase', 'display': 'block', 'marginBottom': '3px'}

        popup_html = html.Div([
            # ── En-tête ──────────────────────────────────────────────────
            html.Div([
                html.Div(city['city'], style={
                    'fontSize': '15px', 'fontWeight': '800', 'color': col,
                    'letterSpacing': '-0.01em',
                }),
                html.Div(city.get('region', ''), style={
                    'fontSize': '10px', 'color': '#7a90b5',
                    'textTransform': 'uppercase', 'letterSpacing': '0.07em',
                }),
            ], style={'marginBottom': '9px', 'paddingBottom': '8px',
                      'borderBottom': f'1px solid {col}30'}),

            # ── Badge niveau ─────────────────────────────────────────────
            html.Div([
                html.Span(lbl, style={
                    'fontSize': '11px', 'fontWeight': '700', 'color': col,
                    'background': f'{col}22', 'padding': '3px 14px',
                    'borderRadius': '99px', 'border': f'1px solid {col}55',
                })
            ], style={'textAlign': 'center', 'marginBottom': '10px'}),

            # ── Métriques principales ────────────────────────────────────
            html.Div([
                html.Div([
                    html.Span("AQI", style=lbl_style),
                    html.Span(str(aqi), style={
                        'fontSize': '26px', 'fontWeight': '900', 'color': col, 'lineHeight': '1',
                    }),
                ], style={'textAlign': 'center', 'flex': '1'}),
                html.Div(style=sep_style),
                html.Div([
                    html.Span("PM2.5", style=lbl_style),
                    html.Span(f"{city.get('pm25', '--')}", style={
                        'fontSize': '18px', 'fontWeight': '700', 'color': '#ff6b6b',
                    }),
                    html.Span(" µg/m³", style={'fontSize': '9px', 'color': '#7a90b5'}),
                ], style={'textAlign': 'center', 'flex': '1'}),
                html.Div(style=sep_style),
                html.Div([
                    html.Span("NO₂", style=lbl_style),
                    html.Span(f"{city.get('no2', '--')}", style={
                        'fontSize': '18px', 'fontWeight': '700', 'color': '#00d4ff',
                    }),
                    html.Span(" µg/m³", style={'fontSize': '9px', 'color': '#7a90b5'}),
                ], style={'textAlign': 'center', 'flex': '1'}),
            ], style={
                'display': 'flex', 'alignItems': 'center',
                'background': 'rgba(0,0,0,0.12)', 'borderRadius': '8px',
                'padding': '8px 4px', 'marginBottom': '8px',
            }),

            # ── Ligne SO₂ + tendance ─────────────────────────────────────
            html.Div([
                html.Div([
                    html.I(className=f"fas {trend_ico}",
                           style={'color': trend_col, 'fontSize': '9px', 'marginRight': '4px'}),
                    html.Span(
                        f"{abs(trend):.1f}% vs hier" if trend != 0 else "Stable",
                        style={'fontSize': '10px', 'color': trend_col},
                    ),
                ], style={'display': 'flex', 'alignItems': 'center'}),
                html.Div([
                    html.Span("SO₂ ", style={'fontSize': '10px', 'color': '#7a90b5'}),
                    html.Span(f"{city.get('so2', '--')} µg/m³",
                              style={'fontSize': '10px', 'color': '#a78bfa', 'fontWeight': '600'}),
                ]),
            ], style={'display': 'flex', 'justifyContent': 'space-between', 'alignItems': 'center'}),

        ], style={
            'minWidth': '230px', 'maxWidth': '260px', 'padding': '12px 14px',
            'fontFamily': 'Inter, sans-serif', 'lineHeight': '1.4',
        })

        markers.append(dl.CircleMarker(
            center=[city['lat'], city['lon']],
            radius=max(6, min(18, aqi / 12)),
            color=col, fillColor=col, fillOpacity=0.7, weight=2,
            id={'type': 'city-marker', 'index': city['city']},
            n_clicks=0,
        ))

    return dl.Map(
        children=[
            dl.TileLayer(url=tile_url, attribution='&copy; OpenStreetMap & CartoDB',
                         id=f'map-tile-layer-{theme}'),
            dl.GeoJSON(
                url='/assets/cameroon_level1.geojson',
                id=f'cameroon-regions-layer-{theme}',
                style={
                    'color': '#2a4070' if theme == 'dark' else '#a0b8d0',
                    'weight': 1.8,
                    'fillColor': '#00d4ff' if theme == 'dark' else '#0284c7',
                    'fillOpacity': 0.04,
                    'dashArray': '4 3',
                    'className': 'cameroon-border-layer',
                }
            ),
            *markers,
            dl.ScaleControl(position='bottomleft'),
        ],
        center=[5.5, 12.3],
        zoom=6,
        style={'height': '340px', 'width': '100%', 'borderRadius': '12px'},
        id=f'dynamic-map-{theme}'
    )
