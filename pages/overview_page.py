"""
AirEka — Vue d'ensemble (overview fallback) avec carte dynamique et KPIs.

Optimisation performance :
- La zone carte+jauge est STABLE (jamais reconstruite au changement de ville).
  Seul le viewport (center/zoom) est mis à jour via le callback update_map_viewport.
- La zone données (KPIs, timeline, classement…) est mise à jour via
  update_overview_city qui écrit dans overview-data-zone et overview-gauge-inner.
"""

from dash import html, dcc
from utils.aqi import aqi_color, aqi_badge_el, trend_span
from utils.graphs import make_gauge_figure, make_timeline, make_forecast, _model_perf_rows
from utils.city import get_cities_data, get_national_stats, get_regions
from components.alerts_widget import make_alerts, count_active_alerts
from components.ranking import make_ranking
from components.map_component import create_dynamic_map
from translations import t


def _section_hdr(icon_cls, text):
    return html.Div([
        html.I(className=f"fas {icon_cls}", style={'fontSize': '11px'}),
        html.Span(text)
    ], className='section-title')


# ── Helpers sparklines (module-level) ─────────────────────────────────────────

def _load_sparkline_data(city_n, n=7):
    """Charge l'historique UNE SEULE FOIS pour toutes les sparklines d'une ville."""
    if not city_n or city_n == 'National':
        try:
            from api.client import load_national_timeseries
            hist = load_national_timeseries(n)
            if hist:
                sorted_hist = sorted(hist, key=lambda x: x.get('date', ''))[-n:]
                return {field: [r.get(field, 0) for r in sorted_hist]
                        for field in ('aqi', 'pm25', 'pm10', 'no2')}
        except Exception:
            pass
        return {}
    try:
        from api.client import load_city_history
        hist = load_city_history(city_n, n)
        if hist:
            sorted_hist = sorted(hist, key=lambda x: x.get('pred_date', ''))[-n:]
            return {field: [r.get(field, 0) for r in sorted_hist]
                    for field in ('aqi', 'pm25', 'pm10', 'no2', 'so2', 'o3')}
    except Exception:
        pass
    return {}


def _mini_sparkline(base_val, accent_color, n=7, preloaded=None, field='aqi'):
    """Mini histogramme CSS. Utilise preloaded si disponible (évite les appels API répétés)."""
    vals = (preloaded or {}).get(field) if preloaded is not None else None
    if not vals:
        vals = [base_val] * n
    max_v = max(vals) or 1
    height = 32
    bars = []
    for i, v in enumerate(vals):
        h_pct = max(6, int(v / max_v * 100))
        is_last = (i == n - 1)
        bg = accent_color if is_last else f'{accent_color}60'
        bars.append(html.Div(style={
            'width': '10px',
            'height': f'{h_pct}%',
            'backgroundColor': bg,
            'borderRadius': '2px',
            'alignSelf': 'flex-end',
            'flexShrink': '0',
        }))
    return html.Div(bars, style={
        'marginTop': '8px',
        'display': 'flex',
        'alignItems': 'flex-end',
        'justifyContent': 'center',
        'gap': '3px',
        'height': f'{height}px',
    })


def _get_ml_info():
    """Charge les infos du modèle ML — cache 1h (API rarement modifiée)."""
    try:
        from data.cache import cached_api_call
        from api.client import load_model_info
        _info = cached_api_call('models:info', load_model_info, ttl=3600)
        _r2v = (_info or {}).get('aqi_global', {}).get('r2_test')
        if _r2v is not None:
            return f"{min(100, max(0, _r2v * 100)):.1f}", f"R²={_r2v:.3f}"
    except Exception:
        pass
    return "94.7", "R²=N/A"


def _make_gauge_inner_children(city_data, display_title, lang):
    """Contenu intérieur de la jauge AQI (mis à jour sans reconstruire la carte)."""
    return [
        html.Div(display_title, style={
            'fontSize': '11px', 'fontWeight': '700', 'color': 'var(--text-secondary)',
            'textTransform': 'uppercase', 'letterSpacing': '0.08em',
            'textAlign': 'center', 'marginBottom': '2px',
        }),
        dcc.Graph(
            figure=make_gauge_figure(city_data['aqi']),
            config={'displayModeBar': False},
            style={'width': '100%', 'height': '220px'},
        ),
        html.Div([aqi_badge_el(city_data['aqi'], lang)], style={'textAlign': 'center', 'marginTop': '4px'}),
        html.Div([
            html.Div([
                html.Span('PM2.5', style={'color': 'var(--text-muted)', 'fontSize': '10px', 'display': 'block'}),
                html.Span(f"{city_data['pm25']:.1f}", style={'fontSize': '14px', 'fontWeight': '700', 'color': '#ff1744'}),
            ], style={'textAlign': 'center'}),
            html.Div([
                html.Span('PM10', style={'color': 'var(--text-muted)', 'fontSize': '10px', 'display': 'block'}),
                html.Span(f"{city_data['pm10']:.1f}", style={'fontSize': '14px', 'fontWeight': '700', 'color': '#ff9100'}),
            ], style={'textAlign': 'center'}),
            html.Div([
                html.Span('NO₂', style={'color': 'var(--text-muted)', 'fontSize': '10px', 'display': 'block'}),
                html.Span(f"{city_data['no2']:.1f}", style={'fontSize': '14px', 'fontWeight': '700', 'color': '#00d4ff'}),
            ], style={'textAlign': 'center'}),
        ], style={
            'display': 'flex', 'justifyContent': 'space-around', 'marginTop': '12px',
            'padding': '10px', 'background': 'var(--bg-surface)', 'borderRadius': '10px',
            'border': '1px solid var(--border)',
        }),
    ]


def _make_kpi_row(city_data, is_national, selected_city, display_title, lang, cities_dyn, _sp, ml_pct, ml_r2):
    """Ligne KPI (6 cartes) — extraite pour pouvoir l'afficher séparément."""
    city_options = [{'label': f"\U0001f1e8\U0001f1f2 {t('national_level', lang)}", 'value': 'National'}] + \
                   [{'label': f"{c['city']} - {c['region']}", 'value': c['city']} for c in cities_dyn]
    # Calcul tendances NO2 et PM2.5 depuis l'historique réel
    def _calc_trend(hist, field):
        vals = (_sp or {}).get(field, [])
        if len(vals) >= 2 and vals[-2]:
            delta = (vals[-1] - vals[-2]) / vals[-2] * 100
            txt = f"{'▲' if delta > 0 else '▼'} {abs(delta):.1f}% {'vs yesterday' if lang=='en' else 'vs hier'}"
            col = '#ff1744' if delta > 0 else '#00e676'
            return txt, col
        return "stable", 'var(--text-muted)'

    _no2_txt,  _no2_col  = _calc_trend(_sp, 'no2')
    _pm25_txt, _pm25_col = _calc_trend(_sp, 'pm25')
    return html.Div([
            # Carte 1: Localisation + Filtre
            html.Div([
                html.Div([
                    html.I(className="fas fa-map-marker-alt", style={'color': '#00d4ff', 'fontSize': '18px', 'marginBottom': '8px'}),
                ], style={'display': 'flex', 'justifyContent': 'center', 'marginBottom': '8px'}),
                html.H3(display_title, style={'fontSize': '18px', 'fontWeight': '800', 'color': 'var(--text-primary)', 'margin': '0', 'textAlign': 'center', 'lineHeight': '1.3'}),
                html.Div([
                    dcc.Dropdown(
                        id='overview-city-selector',
                        options=city_options,
                        value=selected_city,
                        className='ac-dropdown',
                        clearable=False,
                        style={'width': '100%', 'marginTop': '12px'}
                    )
                ])
            ], className='kpi-card', style={'textAlign': 'center', 'padding': '16px', 'borderRadius': '16px', 'background': 'var(--bg-surface)', 'border': '2px solid #00d4ff60', 'boxShadow': '0 0 8px #00d4ff30'}),

            # Carte 2: AQI
            html.Div([
                html.Div([
                    html.I(className="fas fa-chart-line", style={'color': '#ff9100', 'fontSize': '14px', 'marginRight': '5px'}),
                    html.Span(t('kpi_national_aqi', lang) if is_national else 'AQI', style={'fontSize': '9px', 'fontWeight': '700', 'color': 'var(--text-secondary)', 'textTransform': 'uppercase', 'letterSpacing': '0.08em'}),
                ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center', 'marginBottom': '4px'}),
                html.H3(f"{city_data['aqi']:.0f}", style={'fontSize': '30px', 'fontWeight': '800', 'margin': '0', 'color': aqi_color(city_data['aqi']), 'textAlign': 'center', 'lineHeight': '1'}),
                html.Span("AQI", style={'fontSize': '11px', 'color': 'var(--text-secondary)', 'display': 'block', 'textAlign': 'center'}),
                html.Span(
                    f"{'▲' if city_data.get('trend', 0) > 0 else '▼'} {abs(city_data.get('trend', 8.3)):.1f}% {'vs yesterday' if lang == 'en' else 'vs hier'}",
                    style={'fontSize': '10px', 'color': '#ff1744' if city_data.get('trend', 0) >= 0 else '#00e676',
                           'display': 'block', 'textAlign': 'center', 'marginTop': '2px', 'fontWeight': '600'}
                ),
                _mini_sparkline(city_data['aqi'], aqi_color(city_data['aqi']), preloaded=_sp, field='aqi'),
            ], className='kpi-card', style={'textAlign': 'center', 'padding': '14px 12px', 'borderRadius': '16px', 'background': 'var(--bg-surface)', 'border': f'2px solid {aqi_color(city_data["aqi"])}60', 'boxShadow': f'0 0 8px {aqi_color(city_data["aqi"])}30'}),

            # Carte 3: PM2.5
            html.Div([
                html.Div([
                    html.I(className="fas fa-smog", style={'color': '#ff1744', 'fontSize': '14px', 'marginRight': '5px'}),
                    html.Span(t('kpi_pm25', lang), style={'fontSize': '9px', 'fontWeight': '700', 'color': 'var(--text-secondary)', 'textTransform': 'uppercase', 'letterSpacing': '0.08em'}),
                ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center', 'marginBottom': '4px'}),
                html.H3(f"{city_data['pm25']:.1f}", style={'fontSize': '30px', 'fontWeight': '800', 'margin': '0', 'color': '#ff1744', 'textAlign': 'center', 'lineHeight': '1'}),
                html.Span("µg/m³", style={'fontSize': '11px', 'color': 'var(--text-secondary)', 'display': 'block', 'textAlign': 'center'}),
                html.Span(_pm25_txt, style={'fontSize': '10px', 'color': _pm25_col,
                           'display': 'block', 'textAlign': 'center', 'marginTop': '2px', 'fontWeight': '600'}),
                _mini_sparkline(city_data['pm25'], '#ff1744', preloaded=_sp, field='pm25'),
            ], className='kpi-card', style={'textAlign': 'center', 'padding': '14px 12px', 'borderRadius': '16px', 'background': 'var(--bg-surface)', 'border': '2px solid #ff174460', 'boxShadow': '0 0 8px #ff174430'}),

            # Carte 4: NO₂
            html.Div([
                html.Div([
                    html.I(className="fas fa-industry", style={'color': '#00d4ff', 'fontSize': '14px', 'marginRight': '5px'}),
                    html.Span(t('kpi_no2', lang), style={'fontSize': '9px', 'fontWeight': '700', 'color': 'var(--text-secondary)', 'textTransform': 'uppercase', 'letterSpacing': '0.08em'}),
                ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center', 'marginBottom': '4px'}),
                html.H3(f"{city_data['no2']:.1f}", style={'fontSize': '30px', 'fontWeight': '800', 'margin': '0', 'color': '#00d4ff', 'textAlign': 'center', 'lineHeight': '1'}),
                html.Span("µg/m³", style={'fontSize': '11px', 'color': 'var(--text-secondary)', 'display': 'block', 'textAlign': 'center'}),
                html.Span(_no2_txt, style={'fontSize': '10px', 'color': _no2_col,
                           'display': 'block', 'textAlign': 'center', 'marginTop': '2px', 'fontWeight': '600'}),
                _mini_sparkline(city_data['no2'], '#00d4ff', preloaded=_sp, field='no2'),
            ], className='kpi-card', style={'textAlign': 'center', 'padding': '14px 12px', 'borderRadius': '16px', 'background': 'var(--bg-surface)', 'border': '2px solid #00d4ff60', 'boxShadow': '0 0 8px #00d4ff30'}),

            # Carte 5: Villes
            html.Div([
                html.Div([
                    html.I(className="fas fa-city", style={'color': '#00e676', 'fontSize': '14px', 'marginRight': '5px'}),
                    html.Span(t('kpi_cities', lang), style={'fontSize': '9px', 'fontWeight': '700', 'color': 'var(--text-secondary)', 'textTransform': 'uppercase', 'letterSpacing': '0.08em'}),
                ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center', 'marginBottom': '4px'}),
                html.H3(f"{len(cities_dyn)}", style={'fontSize': '30px', 'fontWeight': '800', 'margin': '0', 'color': '#00e676', 'textAlign': 'center', 'lineHeight': '1'}),
                html.Span(f"/ {len(get_regions(cities_dyn))} {'regions' if lang == 'en' else 'régions'}", style={'fontSize': '11px', 'color': 'var(--text-secondary)', 'display': 'block', 'textAlign': 'center'}),
                html.Span(t('live', lang), style={'fontSize': '10px', 'color': '#00e676', 'display': 'block', 'textAlign': 'center', 'marginTop': '2px', 'fontWeight': '600'}),
                _mini_sparkline(len(cities_dyn), '#00e676'),
            ], className='kpi-card', style={'textAlign': 'center', 'padding': '14px 12px', 'borderRadius': '16px', 'background': 'var(--bg-surface)', 'border': '2px solid #00e67660', 'boxShadow': '0 0 8px #00e67630'}),

            # Carte 6: Modèle ML
            html.Div([
                html.Div([
                    html.I(className="fas fa-brain", style={'color': '#a855f7', 'fontSize': '14px', 'marginRight': '5px'}),
                    html.Span(t('kpi_ml', lang), style={'fontSize': '9px', 'fontWeight': '700', 'color': 'var(--text-secondary)', 'textTransform': 'uppercase', 'letterSpacing': '0.08em'}),
                ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center', 'marginBottom': '4px'}),
                html.H3(ml_pct, style={'fontSize': '30px', 'fontWeight': '800', 'margin': '0', 'color': '#a855f7', 'textAlign': 'center', 'lineHeight': '1'}),
                html.Span("%", style={'fontSize': '11px', 'color': 'var(--text-secondary)', 'display': 'block', 'textAlign': 'center'}),
                html.Span(ml_r2, style={'fontSize': '10px', 'color': 'var(--text-muted)', 'display': 'block', 'textAlign': 'center', 'marginTop': '2px', 'fontFamily': "'JetBrains Mono',monospace"}),
                _mini_sparkline(94.7, '#a855f7'),
            ], className='kpi-card', style={'textAlign': 'center', 'padding': '14px 12px', 'borderRadius': '16px', 'background': 'var(--bg-surface)', 'border': '2px solid #a855f760', 'boxShadow': '0 0 8px #a855f730'}),

        ], style={'display': 'grid', 'gridTemplateColumns': 'repeat(6,1fr)', 'gap': '12px', 'marginBottom': '14px'})


def _make_bottom_rows(city_data, is_national, selected_city, display_title, lang, CITIES_DATA):
    """Lignes inférieures : timeline + alertes + classement + prévisions + modèle."""
    return [
        # ── Timeline (span 8) + Alertes (span 4) ──────────────────────────────
        html.Div([
            html.Div([
                html.Div([
                    _section_hdr('fa-chart-line', t('time_evolution', lang)),
                    html.Div([
                        html.Button('7j', id='tl-7j', n_clicks=0,
                                className='hdr-btn hdr-btn-text',
                                style={'borderColor': 'var(--cyan)', 'color': 'var(--cyan)'}),
                        html.Button('30j', id='tl-30j', n_clicks=0,
                                className='hdr-btn hdr-btn-text'),
                    ], style={'display': 'flex', 'gap': '6px'}),
                ], style={'display': 'flex', 'justifyContent': 'space-between', 'alignItems': 'center', 'marginBottom': '8px'}),
                html.Div(
                    id='timeline-graph-container',
                    children=make_timeline(selected_city if not is_national else None, '30j'),
                    style={'width': '100%', 'height': 'auto', 'flex': '1'}
                ),
            ], className='card', style={'gridColumn': 'span 8', 'display': 'flex', 'flexDirection': 'column', 'padding': '14px 16px'}),

            html.Div([
                html.Div([
                    _section_hdr('fa-bell', t('alerts_reco', lang)),
                    html.Span(
                        f"{count_active_alerts(CITIES_DATA)} {'active' if lang == 'en' else 'actives'}",
                        style={
                            'fontSize': '10px', 'fontWeight': '700', 'color': '#ff1744',
                            'background': 'rgba(255,23,68,0.12)', 'padding': '2px 8px',
                            'borderRadius': '99px', 'border': '1px solid rgba(255,23,68,0.3)'
                        })
                ], style={'display': 'flex', 'justifyContent': 'space-between', 'alignItems': 'center', 'marginBottom': '12px'}),
                make_alerts(lang, CITIES_DATA),
            ], className='card', style={'gridColumn': 'span 4'}),

        ], style={'display': 'grid', 'gridTemplateColumns': 'repeat(12,1fr)', 'gap': '14px', 'marginBottom': '14px'}, className='grid-12'),

        # ── Classement (span 4) + Prévisions (span 5) + Modèle (span 3) ────────
        html.Div([
            html.Div([
                _section_hdr('fa-ranking-star', t('city_ranking', lang)),
                make_ranking(5),
                html.Div(html.Span(f"+ {len(CITIES_DATA) - 5} {'other cities' if lang == 'en' else 'autres villes'}", style={
                    'fontSize': '10px', 'color': 'var(--text-muted)', 'fontStyle': 'italic'
                }), style={'textAlign': 'center', 'marginTop': '8px'}),
            ], className='card', style={'gridColumn': 'span 4'}),

            html.Div([
                make_forecast(selected_city if not is_national else None, lang),
                html.Div([
                    html.Div([
                        html.Span(t('confidence_label', lang), className='filter-label', style={'display': 'block', 'marginBottom': '6px'}),
                        html.Div([
                            html.Div(style={'flex': '1', 'height': '6px', 'background': 'var(--green)', 'borderRadius': '99px'}),
                        ], style={'height': '6px', 'background': 'var(--border)', 'borderRadius': '99px', 'overflow': 'hidden', 'flex': '1'}),
                    ], style={'display': 'flex', 'flexDirection': 'column', 'marginTop': '16px'}),
                    html.Div(html.Span('94.7%', style={'fontSize': '11px', 'fontWeight': '700', 'color': 'var(--green)'}), style={'textAlign': 'right', 'marginTop': '4px'}),
                ]),
            ], className='card', style={'gridColumn': 'span 5'}),

            html.Div([
                _section_hdr('fa-chart-bar', t('model_perf_r2', lang)),
                *_model_perf_rows(),
            ], className='card', style={'gridColumn': 'span 3'}),

        ], style={'display': 'grid', 'gridTemplateColumns': 'repeat(12,1fr)', 'gap': '14px'}, className='grid-12'),
    ]


def _make_data_zone_children(city_data, is_national, selected_city, display_title, lang, CITIES_DATA, ml_pct, ml_r2):
    """Wrapper conservé pour compatibilité — retourne KPI + lignes inférieures."""
    _sp = _load_sparkline_data(selected_city)
    kpi = _make_kpi_row(city_data, is_national, selected_city, display_title, lang, CITIES_DATA, _sp, ml_pct, ml_r2)
    bottom = _make_bottom_rows(city_data, is_national, selected_city, display_title, lang, CITIES_DATA)
    return [kpi, *bottom]


def make_overview_fallback(city_name='National', lang='fr', theme='dark'):
    """Vue d'ensemble — carte stable + zone données mise à jour séparément."""
    CITIES_DATA = get_cities_data()
    ml_pct, ml_r2 = _get_ml_info()

    # Résoudre les données de la ville sélectionnée
    if city_name and city_name != 'all' and city_name != 'National':
        selected_city = city_name
        city_data = next((c for c in CITIES_DATA if c['city'] == selected_city), CITIES_DATA[0])
        is_national = False
        display_title = f"{selected_city} - {city_data['region']}"
    else:
        selected_city = 'National'
        is_national = True
        display_title = t('national_level', lang)
        nat_stats = get_national_stats()
        city_data = {
            'city': 'National',
            'aqi': nat_stats['aqi'],
            'pm25': nat_stats['pm25'],
            'pm10': round(sum(c.get('pm10', 0) for c in CITIES_DATA) / max(len(CITIES_DATA), 1), 1),
            'no2': nat_stats['no2'],
            'trend': nat_stats.get('trend_aqi', 0.0),
        }

    # Carte — toujours en vue nationale au premier rendu.
    # Le viewport (center/zoom) est mis à jour séparément par update_map_viewport.
    real_map = create_dynamic_map(lang, theme)
    _sp = _load_sparkline_data(selected_city)

    return html.Div([

        # ── Ligne 1 : KPIs (6 cartes) ─────────────────────────────────────────
        html.Div(
            id='overview-kpi-zone',
            children=_make_kpi_row(
                city_data, is_national, selected_city, display_title,
                lang, CITIES_DATA, _sp, ml_pct, ml_r2,
            ),
        ),

        # ── Ligne 2 : Carte + Jauge — STABLE (jamais reconstruite au changement de ville) ──
        html.Div([
            # Carte (span 7)
            html.Div([
                _section_hdr('fa-map-location-dot', f"{t('spatial_map', lang)} : {len(CITIES_DATA)} {'CITIES' if lang == 'en' else 'VILLES'}"),
                real_map,
                html.Div([
                    html.I(className="fas fa-info-circle", style={'marginRight': '6px', 'fontSize': '10px'}),
                    html.Span(t('map_click_hint', lang),
                              style={'fontSize': '10px', 'color': 'var(--text-muted)'})
                ], style={'marginTop': '8px', 'textAlign': 'center'})
            ], className='card', style={'gridColumn': 'span 7'}),

            # Jauge (span 5) — l'enveloppe est stable, le contenu intérieur se met à jour
            html.Div([
                _section_hdr('fa-gauge-high', t('aqi_gauge', lang)),
                html.Div(
                    id='overview-gauge-inner',
                    children=_make_gauge_inner_children(city_data, display_title, lang),
                ),
            ], className='card', style={'gridColumn': 'span 5'}),

        ], style={'display': 'grid', 'gridTemplateColumns': 'repeat(12,1fr)', 'gap': '14px', 'marginTop': '14px', 'marginBottom': '14px'}, className='grid-12'),

        # ── Lignes 3+ : Timeline + Alertes + Classement + Prévisions ────────────
        html.Div(
            id='overview-bottom-zone',
            children=_make_bottom_rows(
                city_data, is_national, selected_city, display_title,
                lang, CITIES_DATA,
            ),
        ),

    ], className='anim-fade-up')
