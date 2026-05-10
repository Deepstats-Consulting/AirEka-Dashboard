"""
AirEka -- Callbacks : page d'ensemble (overview, stats, timeline, map city select).
"""
import dash
from dash import html, dcc, ctx, ALL, MATCH, Input, Output, State
import pandas as pd
from datetime import datetime, timedelta
import plotly.graph_objects as go
import random

from utils.aqi import aqi_color, aqi_icon, aqi_label
from utils.city import get_cities_data
from utils.graphs import make_timeline
from pages.overview_page import make_overview_fallback
from translations import t
from data.cache import cache_get, cache_set


def register_overview_callbacks(app):
    _register(app)


def _register(app):
    @app.callback(
        Output('stats-dynamic-content', 'children'),
        Input('stats-city-selector', 'value'),
        Input('store-lang', 'data'),
        State('store-theme', 'data'),
        prevent_initial_call=True
    )
    def update_stats_content(selected_city, lang, theme):
        """Met à jour le contenu des statistiques quand la ville change."""
        from pages.researcher.pages import _build_stats_content
        return _build_stats_content(selected_city, lang or 'fr', theme or 'dark')

    # Callback Dash pour le bouton thème — met à jour store-theme


    @app.callback(
        Output('timeline-graph-container', 'children'),
        Input('tl-7j', 'n_clicks'),
        Input('tl-30j', 'n_clicks'),
        Input('overview-city-selector', 'value'),
        prevent_initial_call=True,
    )
    def update_timeline(n_7j, n_30j, selected_city):
        """Met à jour le graphique selon le bouton (7j/30j) ou le changement de ville."""
        triggered_id = ctx.triggered_id
        timerange = '7j' if triggered_id == 'tl-7j' else '30j'
        city_name = None if (not selected_city or selected_city == 'National') else selected_city
        return make_timeline(city_name, timerange)


    @app.callback(
        Output('overview-city-selector', 'value'),
        Input({'type': 'select-city', 'index': ALL}, 'n_clicks'),
        prevent_initial_call=True
    )
    def select_city_from_map(clicks):
        """Change la ville sélectionnée quand on clique sur le bouton dans la popup"""
        triggered_id = ctx.triggered_id
        if triggered_id and isinstance(triggered_id, dict):
            city_name = triggered_id.get('index')
            return city_name
        return dash.no_update


    # Callbacks ciblés au changement de ville (sans reconstruire la carte)


    @app.callback(
        Output('overview-kpi-zone', 'children'),
        Output('overview-bottom-zone', 'children'),
        Output('overview-gauge-inner', 'children'),
        Input('overview-city-selector', 'value'),
        Input('store-lang', 'data'),
        prevent_initial_call=True,
    )
    def update_overview_city(selected_city, lang):
        """Met à jour les KPIs, les lignes inférieures et la jauge sans reconstruire la carte."""
        from pages.overview_page import _make_kpi_row, _make_bottom_rows, _make_gauge_inner_children, _get_ml_info, _load_sparkline_data
        from utils.city import get_national_stats
        lang = lang or 'fr'
        CITIES_DATA = get_cities_data()

        if selected_city and selected_city not in ('all', 'National'):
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

        ml_pct, ml_r2 = _get_ml_info()
        _sp = _load_sparkline_data(selected_city)
        kpi_zone = _make_kpi_row(city_data, is_national, selected_city, display_title,
                                 lang, CITIES_DATA, _sp, ml_pct, ml_r2)
        bottom_zone = _make_bottom_rows(city_data, is_national, selected_city, display_title,
                                        lang, CITIES_DATA)
        gauge_inner = _make_gauge_inner_children(city_data, display_title, lang)
        return kpi_zone, bottom_zone, gauge_inner


    @app.callback(
        Output('dynamic-map-dark', 'center', allow_duplicate=True),
        Output('dynamic-map-dark', 'zoom', allow_duplicate=True),
        Input('overview-city-selector', 'value'),
        prevent_initial_call=True,
    )
    def update_map_viewport_dark(city_name):
        if not city_name or city_name in ('all', 'National'):
            return [5.5, 12.3], 6
        cities = get_cities_data()
        city = next((c for c in cities if c['city'] == city_name), None)
        if city:
            return [city['lat'], city['lon']], 10
        return [5.5, 12.3], 6

    @app.callback(
        Output('dynamic-map-light', 'center', allow_duplicate=True),
        Output('dynamic-map-light', 'zoom', allow_duplicate=True),
        Input('overview-city-selector', 'value'),
        prevent_initial_call=True,
    )
    def update_map_viewport_light(city_name):
        if not city_name or city_name in ('all', 'National'):
            return [5.5, 12.3], 6
        cities = get_cities_data()
        city = next((c for c in cities if c['city'] == city_name), None)
        if city:
            return [city['lat'], city['lon']], 10
        return [5.5, 12.3], 6


    # Callback pour basculer entre onglets Connexion/Inscription


    @app.callback(
        Output('trend-evolution-graph', 'figure'),
        Output('trend-seasonal-graph', 'figure'),
        Output('trend-forecast-container', 'children'),
        Output('trend-evo-label', 'children'),
        Output('trend-seas-label', 'children'),
        Input('trend-city-selector', 'value'),
        Input('store-lang', 'data'),
    )
    def update_trends_graphs(selected_city, lang):
        lang = lang or 'fr'
        _cache_key = f"trends_graphs:{selected_city}:{lang}"
        _hit, _cached = cache_get(_cache_key)
        if _hit:
            return _cached
        CITIES_DATA = get_cities_data()
        _en_fc = (lang == 'en')
        from pages.decision.pages import _graph_ai_block, _ai_trend_block
        is_national = not selected_city or selected_city == 'all'
        if not is_national:
            city_data = next((c for c in CITIES_DATA if c['city'] == selected_city), CITIES_DATA[0])
        else:
            # National synthetic city_data from national stats
            try:
                from api.client import load_national_stats
                nat = load_national_stats() or {}
                city_data = {
                    'city': 'Cameroun (National)',
                    'aqi': nat.get('national_avg_aqi', 80),
                    'pm25': nat.get('national_avg_pm25', 25),
                    'pm10': nat.get('national_avg_pm10', 40),
                    'no2': nat.get('national_avg_no2', 15),
                    'region': 'National',
                }
            except Exception:
                city_data = {'city': 'Cameroun (National)', 'aqi': 80, 'pm25': 25, 'pm10': 40, 'no2': 15, 'region': 'National'}
        ctx_label = (t('view_national', lang) + ' : Cameroun') if is_national else selected_city

        # ── Évolution 7 jours ──────────────────────────────────────────────────────
        try:
            if is_national:
                from api.client import load_national_timeseries
                hist_raw = load_national_timeseries(7)
                if hist_raw:
                    hist_raw = sorted(hist_raw, key=lambda x: x.get('date', ''))
                    dates_7j = [pd.Timestamp(r['date']).strftime('%d/%m') for r in hist_raw]
                    city_7j  = [r.get('aqi', 0) for r in hist_raw]
                else:
                    raise ValueError("vide")
            else:
                from api.client import load_city_history
                hist7 = load_city_history(selected_city, 7)
                if hist7:
                    hist7 = sorted(hist7, key=lambda x: x['pred_date'])
                    dates_7j = [pd.Timestamp(r['pred_date']).strftime('%d/%m') for r in hist7]
                    city_7j  = [r['aqi'] for r in hist7]
                else:
                    raise ValueError("vide")
        except Exception:
            dates_7j = [(datetime.now() - timedelta(days=i)).strftime('%d/%m') for i in range(6, -1, -1)]
            random.seed(hash(selected_city or 'national') % 1000)
            city_7j = [max(20, min(300, city_data['aqi'] + random.randint(-15, 20) + (i * 0.5))) for i in range(7)]

        color_hex = aqi_color(city_data['aqi'])
        r_c = int(color_hex[1:3], 16)
        g_c = int(color_hex[3:5], 16)
        b_c = int(color_hex[5:7], 16)
        fillcolor_rgba = f'rgba({r_c}, {g_c}, {b_c}, 0.2)'

        fig_evo = go.Figure()
        fig_evo.add_trace(go.Scatter(
            x=dates_7j, y=city_7j, mode='lines+markers', name=ctx_label,
            line=dict(color=color_hex, width=3),
            marker=dict(size=8, color=color_hex),
            fill='tozeroy', fillcolor=fillcolor_rgba,
            hovertemplate='<b>%{x}</b><br>AQI: %{y:.0f}<extra></extra>'
        ))
        fig_evo.add_hline(y=100, line_dash='dot', line_color='#ff9100', line_width=1.5,
                          annotation_text="Seuil OMS", annotation_position='top right',
                          annotation_font_size=9, annotation_font_color='#ff9100')
        _y_max = max(city_7j) * 1.15 if city_7j else 200
        fig_evo.update_layout(
            height=280, margin=dict(l=40, r=20, t=30, b=40),
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(tickangle=-45, tickfont=dict(size=10), gridcolor='rgba(30,48,88,0.2)'),
            yaxis=dict(title='AQI', tickfont=dict(size=10), gridcolor='rgba(30,48,88,0.2)',
                       range=[0, _y_max]),
            hovermode='x unified', showlegend=False
        )

        # ── Saisonnalité ───────────────────────────────────────────────────────────
        months = (['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'] if _en_fc
                  else ['Jan','Fév','Mar','Avr','Mai','Jun','Jul','Aoû','Sep','Oct','Nov','Déc'])
        monthly_aqi = [None] * 12
        try:
            if is_national:
                from api.client import load_national_seasonal
                seasonal = load_national_seasonal()
            else:
                from api.client import load_city_seasonal
                seasonal = load_city_seasonal(selected_city)
            for entry in seasonal.get('seasonal', []):
                m = entry.get('month')
                v = entry.get('aqi')
                if m and 1 <= m <= 12 and v:
                    monthly_aqi[m - 1] = round(v, 1)
        except Exception:
            pass
        # Janvier → mois courant uniquement
        _cur_m = datetime.now().month
        months = months[:_cur_m]
        monthly_aqi = [v if v is not None else 0 for v in monthly_aqi[:_cur_m]]
        fig_seasonal = go.Figure()
        fig_seasonal.add_trace(go.Bar(
            x=months, y=monthly_aqi,
            marker_color=[aqi_color(v or 0) for v in monthly_aqi],
            text=[str(v) if v is not None else '' for v in monthly_aqi], textposition='outside',
            textfont=dict(size=9),
            hovertemplate='<b>%{x}</b><br>' + ('Avg AQI' if _en_fc else 'AQI moyen') + ': %{y}<extra></extra>'
        ))
        fig_seasonal.update_layout(
            height=280, margin=dict(l=40, r=20, t=30, b=40),
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(tickfont=dict(size=9), gridcolor='rgba(30,48,88,0.2)'),
            yaxis=dict(title=('Avg AQI' if _en_fc else 'AQI moyen'), tickfont=dict(size=9), gridcolor='rgba(30,48,88,0.2)'),
            showlegend=False
        )

        # ── Prévisions 7 jours ────────────────────────────────────────────────────
        _en_fc = (lang == 'en')
        day_names = (['Mon','Tue','Wed','Thu','Fri','Sat','Sun'] if _en_fc
                     else ['Lun','Mar','Mer','Jeu','Ven','Sam','Dim'])
        try:
            from api.client import load_forecast
            if is_national:
                # Average forecasts from 5 representative cities
                _sample_cities = ['Yaoundé', 'Douala', 'Garoua', 'Bafoussam', 'Maroua']
                _all_fc = []
                for _sc in _sample_cities:
                    _fc = load_forecast(_sc, 7)
                    if _fc:
                        _all_fc.append(sorted(_fc, key=lambda x: x['pred_date']))
                if _all_fc:
                    forecast_days = [day_names[pd.Timestamp(r['pred_date']).weekday()] for r in _all_fc[0]]
                    forecast_values = [
                        round(sum(_all_fc[j][i]['aqi'] for j in range(len(_all_fc))) / len(_all_fc), 1)
                        for i in range(len(_all_fc[0]))
                    ]
                else:
                    raise ValueError("vide")
            else:
                fc7 = load_forecast(selected_city, 7)
                if fc7:
                    fc7 = sorted(fc7, key=lambda x: x['pred_date'])
                    forecast_days   = [day_names[pd.Timestamp(r['pred_date']).weekday()] for r in fc7]
                    forecast_values = [r['aqi'] for r in fc7]
                else:
                    raise ValueError("vide")
        except Exception:
            _today2 = datetime.now().weekday()
            forecast_days = [('Today' if _en_fc else 'Auj.')] + [day_names[(_today2 + i) % 7] for i in range(1, 7)]
            forecast_values = [max(20, min(300, city_data['aqi'] + (hash((selected_city or 'national') + str(i)) % 40) - 15)) for i in range(7)]

        avg_forecast = sum(forecast_values) / len(forecast_values)
        first_val, last_val = forecast_values[0], forecast_values[-1]
        if last_val > first_val:
            trend_icon, trend_color = "fa-arrow-trend-up", "#ff1744"
            comment = f" Légère hausse prévue." if last_val - first_val <= 20 else f" Augmentation significative (+{last_val - first_val:.0f} pts)."
        elif last_val < first_val:
            trend_icon, trend_color = "fa-arrow-trend-down", "#00e676"
            comment = f" Légère baisse, qualité devrait s'améliorer." if first_val - last_val <= 20 else f" Amélioration significative (-{first_val - last_val:.0f} pts)."
        else:
            trend_icon, trend_color = "fa-chart-line", "#ff9100"
            comment = " Tendance stable prévue."

        max_val = max(forecast_values)
        max_idx = forecast_days[forecast_values.index(max_val)]
        if max_val > 150:
            comment += f" Attention: pic attendu à {max_idx} (AQI {max_val:.0f})."
        elif max_val > 100:
            comment += f" Pic modéré à {max_idx} (AQI {max_val:.0f})."

        forecast_cards = []
        for day, val in zip(forecast_days, forecast_values):
            col = aqi_color(val)
            icon_cls, _ = aqi_icon(val)
            forecast_cards.append(html.Div([
                html.Div(day, style={'fontSize': '11px', 'fontWeight': '700', 'color': 'var(--text-secondary)', 'marginBottom': '6px'}),
                html.I(className=f"fas {icon_cls}", style={'fontSize': '22px', 'color': col, 'marginBottom': '6px'}),
                html.Div(f"{val:.0f}", style={'fontSize': '20px', 'fontWeight': '800', 'color': col}),
                html.Div(aqi_label(val)[:4] if len(aqi_label(val)) > 4 else aqi_label(val),
                         style={'fontSize': '9px', 'color': 'var(--text-muted)'})
            ], style={
                'textAlign': 'center', 'padding': '10px 4px', 'borderRadius': '10px',
                'background': f"{col}10", 'border': f'1px solid {col}30', 'flex': '1'
            }))

        forecast_container_children = [
            html.Div([
                html.I(className="fas fa-cloud-sun", style={'color': '#00d4ff', 'marginRight': '8px', 'fontSize': '14px'}),
                html.Span("PRÉVISIONS 7 JOURS", style={'fontWeight': '700', 'fontSize': '12px', 'letterSpacing': '0.05em'}),
                html.Span(ctx_label, style={'marginLeft': 'auto', 'fontSize': '9px', 'color': '#00d4ff', 'fontWeight': '600'})
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '12px'}),
            html.Div(forecast_cards, style={'display': 'flex', 'gap': '6px', 'marginBottom': '12px'}),
            html.Div([
                html.Div([
                    html.I(className="fas fa-chart-simple", style={'color': aqi_color(avg_forecast), 'marginRight': '8px', 'fontSize': '14px'}),
                    html.Span(f"Moyenne sur 7 jours: {avg_forecast:.0f} AQI",
                              style={'fontWeight': '700', 'fontSize': '12px', 'color': aqi_color(avg_forecast)})
                ], style={'marginBottom': '8px'}),
                html.Div([
                    html.I(className=f"fas {trend_icon}", style={'color': trend_color, 'marginRight': '8px', 'fontSize': '12px'}),
                    html.Span(comment, style={'fontSize': '11px', 'color': 'var(--text-secondary)', 'lineHeight': '1.4'})
                ]),
            ], style={
                'padding': '14px', 'background': f"{aqi_color(avg_forecast)}15",
                'borderRadius': '12px', 'border': f"2px solid {aqi_color(avg_forecast)}80",
                'marginTop': '12px'
            }),
            html.Div(id='trend-forecast-ai'),
        ]

        result = fig_evo, fig_seasonal, forecast_container_children, ctx_label, ctx_label
        cache_set(_cache_key, result, ttl=900)
        return result


    @app.callback(
        Output('trend-evolution-ai', 'children'),
        Output('trend-seasonal-ai', 'children'),
        Output('trend-forecast-ai', 'children'),
        Input('trend-city-selector', 'value'),
        Input('store-lang', 'data'),
    )
    def update_trends_ai(selected_city, lang):
        """Charge les blocs IA séparément pour ne pas bloquer les graphiques."""
        from pages.decision.pages import _graph_ai_block
        lang = lang or 'fr'
        CITIES_DATA = get_cities_data()
        is_national = not selected_city or selected_city == 'all'
        if not is_national:
            city_data = next((c for c in CITIES_DATA if c['city'] == selected_city), CITIES_DATA[0])
        else:
            try:
                from api.client import load_national_stats
                nat = load_national_stats() or {}
                city_data = {'city': 'Cameroun', 'aqi': nat.get('national_avg_aqi', 80),
                             'pm25': nat.get('national_avg_pm25', 25), 'pm10': 40, 'no2': 15, 'region': 'National'}
            except Exception:
                city_data = {'city': 'Cameroun', 'aqi': 80, 'pm25': 25, 'pm10': 40, 'no2': 15, 'region': 'National'}

        # ── Historique 7j pour bloc IA évolution ──────────────────────────────
        try:
            if is_national:
                from api.client import load_national_timeseries
                hist_raw = load_national_timeseries(7)
                city_7j = [r.get('aqi', 0) for r in sorted(hist_raw, key=lambda x: x.get('date', ''))] if hist_raw else []
            else:
                from api.client import load_city_history
                hist = load_city_history(selected_city, 7)
                city_7j = [r['aqi'] for r in sorted(hist, key=lambda x: x['pred_date'])] if hist else []
        except Exception:
            city_7j = []

        # ── Données saisonnières pour bloc IA saisonnalité ────────────────────
        monthly_aqi = [None] * 12
        try:
            if is_national:
                from api.client import load_national_seasonal
                seasonal = load_national_seasonal()
            else:
                from api.client import load_city_seasonal
                seasonal = load_city_seasonal(selected_city)
            for entry in seasonal.get('seasonal', []):
                m = entry.get('month')
                v = entry.get('aqi')
                if m and 1 <= m <= 12 and v:
                    monthly_aqi[m - 1] = round(v, 1)
        except Exception:
            pass
        seas_vals = [v for v in monthly_aqi if v is not None and v > 0]

        # ── Prévisions 7j pour bloc IA forecast ───────────────────────────────
        forecast_vals = []
        try:
            from api.client import load_forecast
            if is_national:
                _sample_cities = ['Yaoundé', 'Douala', 'Garoua', 'Bafoussam', 'Maroua']
                _all_fc = []
                for _sc in _sample_cities:
                    _fc = load_forecast(_sc, 7)
                    if _fc:
                        _all_fc.append(sorted(_fc, key=lambda x: x['pred_date']))
                if _all_fc:
                    forecast_vals = [
                        round(sum(_all_fc[j][i]['aqi'] for j in range(len(_all_fc))) / len(_all_fc), 1)
                        for i in range(len(_all_fc[0]))
                    ]
            else:
                fc7 = load_forecast(selected_city, 7)
                if fc7:
                    forecast_vals = [r['aqi'] for r in sorted(fc7, key=lambda x: x['pred_date'])]
        except Exception:
            pass

        evo_ai      = _graph_ai_block(city_data, city_7j or [city_data['aqi']] * 7, kind='history', lang=lang)
        seas_ai     = _graph_ai_block(city_data, seas_vals or [city_data['aqi']] * 6, kind='seasonal', lang=lang)
        forecast_ai = _graph_ai_block(city_data, forecast_vals or [city_data['aqi']] * 7, kind='history', lang=lang)
        return evo_ai, seas_ai, forecast_ai

    # ──────────────────────────────────────────────────────────────────────────
    # API Explorer (onglet chercheur) — toggle + exécution réelle
    # ──────────────────────────────────────────────────────────────────────────

    app.clientside_callback(
        """
        function(n, style) {
            if (!n) return window.dash_clientside.no_update;
            return (style && style.display === 'none')
                ? {display: 'block', background: style.background || 'transparent',
                   borderLeft: style.borderLeft || 'none'}
                : {display: 'none', background: style.background || 'transparent',
                   borderLeft: style.borderLeft || 'none'};
        }
        """,
        Output({'type': 'api-panel', 'index': MATCH}, 'style'),
        Input({'type': 'api-toggle', 'index': MATCH}, 'n_clicks'),
        State({'type': 'api-panel', 'index': MATCH}, 'style'),
        prevent_initial_call=True
    )

    @app.callback(
        Output({'type': 'api-response', 'index': MATCH}, 'children'),
        Input({'type': 'api-execute', 'index': MATCH}, 'n_clicks'),
        State({'type': 'api-city', 'index': MATCH}, 'value'),
        State({'type': 'api-days', 'index': MATCH}, 'value'),
        State({'type': 'api-ep-path', 'index': MATCH}, 'data'),
        prevent_initial_call=True
    )
    def execute_api_request(n_clicks, city_val, days_val, ep_path):
        import requests as req
        import json as _json

        if not n_clicks:
            return dash.no_update

        API_BASE = "https://shun004-aireka-api.hf.space"
        url = API_BASE + (ep_path or '/')
        if city_val:
            url = url.replace('{city_name}', str(city_val)).replace('{city}', str(city_val))

        params = {}
        if days_val and '/history' in (ep_path or ''):
            try:
                params['days'] = int(days_val)
            except (ValueError, TypeError):
                pass

        is_csv = ep_path and '/csv' in ep_path

        loading = html.Div([
            html.I(className="fas fa-spinner fa-spin",
                   style={'marginRight': '6px', 'color': '#00d4ff'}),
            html.Span('Exécution en cours…',
                      style={'fontSize': '11px', 'color': 'var(--text-muted)'})
        ])

        try:
            r = req.get(url, params=params, timeout=15)
            status_ok = r.status_code == 200
            status_color = '#00e676' if status_ok else '#ff5252'
            elapsed = f"{r.elapsed.total_seconds() * 1000:.0f}ms"
            status_badge = html.Span(
                f"HTTP {r.status_code}  ·  {elapsed}",
                style={'fontSize': '11px', 'color': status_color, 'fontWeight': '700',
                       'display': 'block', 'marginBottom': '8px',
                       'fontFamily': 'monospace'}
            )

            if is_csv:
                lines = r.text.strip().split('\n')
                preview = '\n'.join(lines[:8]) + ('\n…' if len(lines) > 8 else '')
                return html.Div([
                    status_badge,
                    html.Pre(preview, style={
                        'background': '#0d0d0d', 'borderRadius': '8px', 'padding': '12px',
                        'fontSize': '11px', 'fontFamily': 'monospace', 'color': '#e0e0e0',
                        'maxHeight': '200px', 'overflow': 'auto', 'margin': '0 0 8px 0',
                        'border': f'1px solid {status_color}30'
                    }),
                    html.A([html.I(className="fas fa-download",
                                   style={'marginRight': '5px'}), 'Télécharger CSV'],
                           href=url, target='_blank',
                           style={'color': '#ff9100', 'fontSize': '12px',
                                  'textDecoration': 'none', 'fontWeight': '600'})
                ])

            try:
                data = r.json()
                text = _json.dumps(data, indent=2, ensure_ascii=False)
            except Exception:
                text = r.text

            if len(text) > 4000:
                text = text[:4000] + '\n…(tronqué)'

            return html.Div([
                status_badge,
                html.Pre(text, style={
                    'background': '#0d0d0d', 'border': f'1px solid {status_color}30',
                    'borderRadius': '8px', 'padding': '12px', 'fontSize': '11px',
                    'fontFamily': 'monospace', 'maxHeight': '320px',
                    'overflow': 'auto', 'color': '#e0e0e0', 'margin': '0'
                })
            ])

        except req.exceptions.Timeout:
            return html.Div('Timeout : API indisponible (>15s)',
                            style={'color': '#ff5252', 'fontSize': '12px',
                                   'padding': '8px', 'fontFamily': 'monospace'})
        except Exception as exc:
            return html.Div(f'Erreur : {exc}',
                            style={'color': '#ff5252', 'fontSize': '12px',
                                   'padding': '8px', 'fontFamily': 'monospace'})

    # ── Popup ville : clic sur un marqueur OU fermeture ──────────────────
    @app.callback(
        Output('city-map-popup', 'style'),
        Output('city-modal-title', 'children'),
        Output('city-modal-body', 'children'),
        Input({'type': 'city-marker', 'index': ALL}, 'n_clicks'),
        Input('city-popup-close', 'n_clicks'),
        State('store-lang', 'data'),
        prevent_initial_call=True,
    )
    def open_city_modal(n_clicks_list, close_clicks, lang):
        lang = lang or 'fr'
        _hidden = {'display': 'none'}
        _visible = {'display': 'block'}

        triggered = ctx.triggered_id
        # Fermeture
        if triggered == 'city-popup-close':
            return _hidden, '', ''

        if not n_clicks_list or not any(n for n in n_clicks_list if n):
            return _hidden, '', ''
        if not triggered or not isinstance(triggered, dict):
            return _hidden, '', ''

        city_name = triggered.get('index', '')
        cities = get_cities_data()
        c = next((x for x in cities if x['city'] == city_name), None)
        if not c:
            return _hidden, city_name, ''

        col = aqi_color(c['aqi'])
        lbl = aqi_label(c['aqi'], lang)
        trend = c.get('trend', 0)
        trend_col = '#ff1744' if trend > 0 else '#00e676' if trend < 0 else '#7a90b5'
        trend_ico = 'fa-arrow-trend-up' if trend > 0 else ('fa-arrow-trend-down' if trend < 0 else 'fa-minus')

        def _row(label, value, unit='', color='var(--text-primary)'):
            return html.Div([
                html.Span(label, style={'fontSize': '11px', 'color': 'var(--text-secondary)',
                                        'minWidth': '80px', 'display': 'inline-block'}),
                html.Span(str(value), style={'fontWeight': '700', 'fontSize': '14px', 'color': color}),
                html.Span(f' {unit}', style={'fontSize': '10px', 'color': 'var(--text-muted)'}),
            ], style={'display': 'flex', 'alignItems': 'center', 'gap': '4px',
                      'padding': '6px 0', 'borderBottom': '1px solid var(--border)'})

        title_el = html.Div([
            html.Span(city_name, style={'fontWeight': '800', 'fontSize': '17px', 'color': col}),
            html.Span(f"  ·  {c.get('region', '')}", style={'fontSize': '12px', 'color': 'var(--text-secondary)'}),
        ])

        body_el = html.Div([
            # Badge qualité
            html.Div(
                html.Span(lbl, style={
                    'fontSize': '12px', 'fontWeight': '700', 'color': col,
                    'background': f'{col}22', 'padding': '4px 16px',
                    'borderRadius': '99px', 'border': f'1px solid {col}55',
                }),
                style={'textAlign': 'center', 'marginBottom': '14px'}
            ),
            # AQI principal
            html.Div([
                html.Span('AQI', style={'fontSize': '11px', 'color': 'var(--text-secondary)', 'display': 'block'}),
                html.Span(str(c['aqi']), style={'fontSize': '42px', 'fontWeight': '900', 'color': col, 'lineHeight': '1'}),
            ], style={'textAlign': 'center', 'marginBottom': '14px'}),
            # Polluants
            _row('PM2.5', c.get('pm25', '--'), 'µg/m³', '#ff6b6b'),
            _row('PM10',  c.get('pm10', '--'), 'µg/m³', '#ff9100'),
            _row('NO₂',   c.get('no2', '--'),  'µg/m³', '#00d4ff'),
            _row('SO₂',   c.get('so2', '--'),  'µg/m³', '#a78bfa'),
            _row('O₃',    c.get('o3', '--'),   'µg/m³', '#00e676'),
            # Tendance
            html.Div([
                html.I(className=f'fas {trend_ico}',
                       style={'color': trend_col, 'marginRight': '6px'}),
                html.Span(
                    f"{abs(trend):.1f}% {'vs hier' if lang=='fr' else 'vs yesterday'}" if trend != 0
                    else ('Stable' if lang=='fr' else 'Stable'),
                    style={'fontSize': '12px', 'color': trend_col, 'fontWeight': '600'}
                ),
            ], style={'marginTop': '10px', 'display': 'flex', 'alignItems': 'center'}),
        ])

        return _visible, title_el, body_el


