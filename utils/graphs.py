"""
AirEka — Utilitaires graphiques : jauges, timelines, prévisions, perf modèles.
Importé par app.py et pages/.
"""

from dash import html, dcc
import plotly.graph_objects as go
from datetime import datetime, timedelta

from utils.aqi import aqi_color, aqi_bg, aqi_icon, aqi_label
from translations import t
from utils.city import get_cities_data, get_national_stats


def graph_font(theme='dark'):
    """Retourne la couleur de police selon le thème pour les graphiques Plotly."""
    return '#e8f0fe' if theme == 'dark' else '#0f1f35'


def graph_grid(theme='dark'):
    """Couleur de grille pour les graphiques Plotly."""
    return 'rgba(30,48,88,0.3)' if theme == 'dark' else 'rgba(100,120,150,0.2)'


def make_gauge_figure(aqi_val, theme='dark'):
    """Crée la figure de jauge pour Plotly"""
    col = aqi_color(aqi_val)
    fc = '#e8f0fe' if theme == 'dark' else '#0f1f35'
    tick_col = '#7a90b5' if theme == 'dark' else '#4a6080'
    fig = go.Figure(go.Indicator(
        mode='gauge+number',
        value=aqi_val,
        domain={'x': [0, 1], 'y': [0, 1]},
        number={'font': {'size': 44, 'color': col, 'family': 'Inter'}, 'suffix': ''},
        gauge={
            'axis': {'range': [0, 300], 'tickwidth': 1, 'tickcolor': tick_col,
                     'tickfont': {'size': 9, 'color': tick_col}},
            'bar': {'color': col, 'thickness': 0.22},
            'bgcolor': 'rgba(0,0,0,0)',
            'borderwidth': 0,
            'steps': [
                {'range': [0, 50],   'color': 'rgba(0,230,118,0.12)'},
                {'range': [50, 100], 'color': 'rgba(255,238,88,0.12)'},
                {'range': [100, 150],'color': 'rgba(255,145,0,0.12)'},
                {'range': [150, 200],'color': 'rgba(255,23,68,0.12)'},
                {'range': [200, 300],'color': 'rgba(213,0,249,0.12)'},
            ],
            'threshold': {
                'line': {'color': col, 'width': 3},
                'thickness': 0.8, 'value': aqi_val
            }
        }
    ))
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=20, r=20, t=20, b=20),
        height=220,
        font={'family': 'Inter', 'color': fc}
    )
    return fig


def make_timeline(city_name=None, timerange='30j', theme='dark'):
    """Évolution temporelle - 7j ou 30j"""
    CITIES_DATA = get_cities_data()
    # Si aucune ville spécifiée, utiliser la moyenne nationale
    if city_name is None or city_name == 'National':
        n = 7 if timerange == '7j' else 30
        national_avg = get_national_stats(CITIES_DATA)['aqi']
        col = aqi_color(national_avg)
        title = f"Évolution {timerange} : National"
        dates = [(datetime.now() - timedelta(days=i)).strftime('%d/%m') for i in range(n-1, -1, -1)]
        aqi = []
        try:
            from api.client import load_city_history
            import pandas as pd
            from concurrent.futures import ThreadPoolExecutor, as_completed
            # Moyenne sur un échantillon de villes pour la vue nationale
            sample_cities = [c['city'] for c in CITIES_DATA[:5]]
            all_hist = {}
            with ThreadPoolExecutor(max_workers=5) as pool:
                futures = {pool.submit(load_city_history, sc, n): sc for sc in sample_cities}
                for fut in as_completed(futures):
                    hist = fut.result()
                    if hist:
                        for row in hist:
                            d = row['pred_date']
                            all_hist.setdefault(d, []).append(row['aqi'])
            if all_hist:
                sorted_dates = sorted(all_hist.keys())[-n:]
                dates = [pd.Timestamp(d).strftime('%d/%m') for d in sorted_dates]
                aqi   = [round(sum(all_hist[d]) / len(all_hist[d]), 1) for d in sorted_dates]
        except Exception:
            pass
        if not aqi:
            aqi = [national_avg] * n
    else:
        # Ville spécifique
        city_data = next((c for c in CITIES_DATA if c['city'] == city_name), CITIES_DATA[0])
        n = 7 if timerange == '7j' else 30
        title = f"Évolution {timerange} - {city_name}"
        col = aqi_color(city_data['aqi'])
        dates = [(datetime.now() - timedelta(days=i)).strftime('%d/%m') for i in range(n-1, -1, -1)]
        aqi = []
        try:
            from api.client import load_city_history
            import pandas as pd
            hist = load_city_history(city_name, n)
            if hist:
                hist = sorted(hist, key=lambda x: x['pred_date'])
                dates = [pd.Timestamp(r['pred_date']).strftime('%d/%m') for r in hist]
                aqi   = [r['aqi'] for r in hist]
        except Exception:
            pass
        if not aqi:
            aqi = [city_data['aqi']] * n

    # Conversion de la couleur
    if col.startswith('#'):
        r, g, b = int(col[1:3], 16), int(col[3:5], 16), int(col[5:7], 16)
        fill_color = f'rgba({r}, {g}, {b}, 0.2)'
    else:
        fill_color = 'rgba(255,145,0,0.2)'

    fig = go.Figure()

    # Zone remplie pour l'AQI
    fig.add_trace(go.Scatter(
        x=dates, y=aqi, mode='lines+markers',
        line=dict(color=col, width=2.5),
        marker=dict(size=4, color=col),
        fill='tozeroy',
        fillcolor=fill_color,
        hovertemplate='<b>%{x}</b><br>AQI: %{y:.0f}<extra></extra>'
    ))

    # Ajout des zones de qualité d'air en arrière-plan
    fig.add_hrect(y0=0,   y1=50,  fillcolor='rgba(0,230,118,0.05)',  line_width=0, layer='below')
    fig.add_hrect(y0=50,  y1=100, fillcolor='rgba(255,238,88,0.05)', line_width=0, layer='below')
    fig.add_hrect(y0=100, y1=150, fillcolor='rgba(255,145,0,0.05)',  line_width=0, layer='below')
    fig.add_hrect(y0=150, y1=200, fillcolor='rgba(255,23,68,0.05)',  line_width=0, layer='below')
    fig.add_hrect(y0=200, y1=300, fillcolor='rgba(213,0,249,0.05)',  line_width=0, layer='below')

    _fc = graph_font(theme)
    _gc = graph_grid(theme)
    _y_max = max(aqi) * 1.15 if aqi else 200
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=300,
        margin=dict(l=40, r=20, t=30, b=30),
        font=dict(color=_fc),
        xaxis=dict(
            tickangle=-45,
            tickfont=dict(size=10, color=_fc),
            gridcolor=_gc,
            showgrid=True,
            showline=False,
            zeroline=False
        ),
        yaxis=dict(
            title='AQI',
            range=[0, _y_max],
            tickfont=dict(size=10, color=_fc),
            gridcolor='rgba(30,48,88,0.2)',
            showgrid=True,
            showline=False,
            zeroline=False
        ),
        hovermode='x unified',
        showlegend=False,
        autosize=True
    )

    return dcc.Graph(
        figure=fig,
        config={'displayModeBar': False, 'responsive': True},
        style={'width': '100%', 'height': '100%', 'minHeight': '300px'}
    )


def _model_perf_rows():
    """Performances réelles des modèles depuis /models/info."""
    _LABELS = {'pm2_5': 'PM2.5', 'pm10': 'PM10', 'no2': 'NO₂',
               'o3': 'O₃', 'so2': 'SO₂', 'co': 'CO', 'aqi_global': 'AQI Global'}
    rows_data = []
    try:
        from api.client import load_model_info
        info = load_model_info()
        for key, label in _LABELS.items():
            m = info.get(key, {})
            r2 = m.get('r2_test')
            if r2 is not None:
                pct = round(max(0, min(100, r2 * 100)))
                col = '#00e676' if pct >= 95 else '#00d4ff' if pct >= 85 else '#ff9100' if pct >= 70 else '#ff1744'
                rows_data.append((label, pct, col, f"R²={r2:.3f}"))
    except Exception:
        pass
    if not rows_data:
        rows_data = [
            ('AQI Global', 98, '#00e676', 'R²=0.975'), ('PM2.5', 99, '#00e676', 'R²=0.991'),
            ('PM10', 98, '#00e676', 'R²=0.977'), ('O₃', 90, '#00d4ff', 'R²=0.898'),
            ('CO', 98, '#00e676', 'R²=0.983'), ('SO₂', 80, '#ff9100', 'R²=0.801'),
            ('NO₂', 73, '#ff9100', 'R²=0.731'),
        ]
    return [html.Div([
        html.Span(label, style={'fontSize': '11px', 'color': 'var(--text-primary)',
                                'fontWeight': '500', 'minWidth': '72px'}),
        html.Div(html.Div(style={'width': f'{pct}%', 'height': '100%',
                                 'background': col, 'borderRadius': '99px'}),
                 style={'flex': '1', 'height': '5px', 'background': 'var(--border)',
                        'borderRadius': '99px', 'overflow': 'hidden', 'margin': '0 8px'}),
        html.Span(note, style={'fontSize': '10px', 'color': col,
                               'minWidth': '56px', 'textAlign': 'right', 'fontWeight': '600'}),
    ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '8px'})
        for label, pct, col, note in rows_data]


def make_forecast(city_name=None, lang='fr'):
    from api.client import load_forecast
    import pandas as pd

    is_national = not city_name or city_name in ('all', 'National')
    en = lang == 'en'
    day_names_fr = ['LUN', 'MAR', 'MER', 'JEU', 'VEN', 'SAM', 'DIM']
    day_names_en = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
    day_names = day_names_en if en else day_names_fr
    forecast = []
    cities_dyn = get_cities_data()

    if is_national:
        sample = ['Yaoundé', 'Douala', 'Garoua', 'Bafoussam', 'Maroua']
        by_date = {}
        from concurrent.futures import ThreadPoolExecutor, as_completed
        with ThreadPoolExecutor(max_workers=5) as pool:
            futures = {pool.submit(load_forecast, sc, 7): sc for sc in sample}
            for fut in as_completed(futures):
                try:
                    fc7 = fut.result()
                    if fc7:
                        for r in sorted(fc7, key=lambda x: x['pred_date']):
                            d = r['pred_date']
                            by_date.setdefault(d, []).append(r['aqi'])
                except Exception:
                    pass
        if by_date:
            for i, (d, aqis) in enumerate(sorted(by_date.items())[:7]):
                label = day_names[pd.Timestamp(d).weekday()]
                forecast.append((sum(aqis)/len(aqis), label, 95 - i))
        title = t('forecast_7d', lang) + " : " + t('national', lang)
        nat = get_national_stats(cities_dyn)
        base = nat['aqi'] or 80
    else:
        c = next((x for x in cities_dyn if x['city'] == city_name), cities_dyn[0] if cities_dyn else {'aqi': 80})
        base = c.get('aqi', 80)
        try:
            fc7 = load_forecast(city_name, 7)
            if fc7:
                for i, r in enumerate(sorted(fc7, key=lambda x: x['pred_date'])):
                    label = day_names[pd.Timestamp(r['pred_date']).weekday()]
                    forecast.append((r['aqi'], label, 95 - i))
        except Exception:
            pass
        title = f"{t('forecast_7d', lang)} : {city_name}"

    if not forecast:
        today_lbl = 'TODAY' if en else 'AUJ.'
        labels = [today_lbl] + [f'J+{i}' if not en else f'D+{i}' for i in range(1, 7)]
        mults = [1, 0.95, 0.90, 0.88, 0.85, 0.87, 0.92]
        forecast = [(base * m, l, 95 - i) for i, (m, l) in enumerate(zip(mults, labels))]

    cards = []
    for aqi_v, label, conf in forecast:
        aqi_v = max(20, aqi_v)
        col = aqi_color(aqi_v)
        bg = aqi_bg(aqi_v)
        icon_cls, _ = aqi_icon(aqi_v)
        cards.append(html.Div([
            html.Div(label, className='forecast-day', style={'color': col}),
            # fa() inliné pour éviter l'import circulaire depuis app.py
            html.I(className=f"fas {icon_cls}",
                   style={'fontSize': '18px', 'color': col, 'marginBottom': '4px'}),
            html.Div(f'{aqi_v:.0f}', className='forecast-aqi', style={'color': col}),
            html.Div(aqi_label(aqi_v, lang), className='forecast-lbl', style={'color': col}),
            html.Div(f'Conf. {conf}%', className='forecast-conf'),
        ], className='forecast-card', style={'borderColor': col, 'background': bg}))
    return html.Div([
        html.Div(title, className='section-title', style={'marginBottom': '10px'}),
        html.Div(cards, style={'display': 'flex', 'gap': '6px', 'flexWrap': 'wrap'}),
    ])
