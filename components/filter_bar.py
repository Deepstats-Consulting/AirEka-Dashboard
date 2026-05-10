"""
AirEka — Filter bar (region + city dropdowns + live national stats).
"""

from dash import html, dcc
from utils.city import get_cities_data, get_regions, get_national_stats
from translations import t


def make_filter_bar(region_val='all', city_val='all', lang='fr'):
    # Données dynamiques depuis l'API (cache TTL)
    cities_dyn = get_cities_data()
    regions_dyn = get_regions(cities_dyn)
    nat = get_national_stats(cities_dyn)
    nat_aqi = nat['aqi']
    trend = nat.get('trend_aqi', 0.0)
    n_cities = nat.get('cities_count') or len(cities_dyn)
    n_regions = len(regions_dyn)

    # Trend couleur + signe
    trend_color = 'var(--red)' if trend > 0 else 'var(--green)' if trend < 0 else 'var(--text-secondary)'
    trend_str = f"+{trend:.1f}%" if trend > 0 else f"{trend:.1f}%"

    # Performances ML dynamiques
    r2_str = 'R²=N/A'
    rmse_str = ''
    try:
        from api.client import load_model_info
        info = load_model_info()
        aqi_info = info.get('aqi_global', {})
        r2 = aqi_info.get('r2_test')
        rmse = aqi_info.get('rmse_test')
        if r2 is not None:
            r2_str = f"R²={r2:.3f}"
        if rmse is not None:
            rmse_str = f" · RMSE={rmse:.1f}"
    except Exception:
        pass

    city_opts_all = [{'label': t('city_all', lang), 'value': 'all'}] + [
        {'label': c['city'], 'value': c['city']} for c in cities_dyn
    ]
    region_opts = [{'label': t('region_all', lang), 'value': 'all'}] + [
        {'label': r, 'value': r} for r in regions_dyn
    ]

    # Valider les valeurs courantes
    valid_cities = [o['value'] for o in city_opts_all]
    city_val = city_val if city_val in valid_cities else 'all'
    valid_regions = [o['value'] for o in region_opts]
    region_val = region_val if region_val in valid_regions else 'all'

    return html.Div([
        html.Div([
            html.Div([
                html.Label(t('region_label', lang), className='filter-label'),
                dcc.Dropdown(
                    id='region-filter',
                    options=region_opts,
                    value=region_val, clearable=False, style={'minWidth': '190px'}, className='ac-dropdown',
                )
            ]),
            html.Div([
                html.Label(t('city_label', lang), className='filter-label'),
                dcc.Dropdown(
                    id='city-filter', options=city_opts_all, value=city_val,
                    clearable=False, style={'minWidth': '170px'}, className='ac-dropdown',
                )
            ]),
            html.Div([
                html.Label(t('dates_label', lang), className='filter-label'),
                html.Div(html.Span('2020 → 2025', style={'fontSize':'12px','fontWeight':'600','color':'var(--cyan)'}),
                         style={'padding':'6px 10px','background':'var(--bg-input)','borderRadius':'8px','border':'1px solid var(--border)','minWidth':'130px'})
            ]),
        ], style={'display':'flex','gap':'16px','alignItems':'flex-end','flexWrap':'wrap'}),
        html.Div([
            html.Div([
                html.Span(t('national', lang).upper(), className='filter-label', style={'display':'block'}),
                html.Div([
                    html.Span(f"{nat_aqi:.0f}", style={'fontSize':'22px','fontWeight':'800','color':'var(--text-primary)','letterSpacing':'-0.03em'}),
                    html.Span(' AQI', style={'fontSize':'11px','color':'var(--text-secondary)','marginLeft':'3px'}),
                    html.Span(f' {trend_str}', style={'fontSize':'11px','color':trend_color,'marginLeft':'8px','fontWeight':'600'}),
                ], style={'display':'flex','alignItems':'baseline'}),
            ]),
            html.Div(style={'width':'1px','height':'32px','background':'var(--border)','margin':'0 16px'}),
            html.Div([
                html.Span(f"{n_cities} {'cities' if lang=='en' else 'villes'}", style={'fontSize':'12px','fontWeight':'600','color':'var(--text-primary)'}),
                html.Span(f" · {n_regions} {'regions' if lang=='en' else 'régions'}", style={'fontSize':'12px','color':'var(--text-secondary)'}),
            ]),
            html.Div(style={'width':'1px','height':'32px','background':'var(--border)','margin':'0 16px'}),
            html.Div([
                html.Span(r2_str, style={'fontSize':'13px','fontWeight':'700','color':'var(--green)'}),
                html.Span(rmse_str, style={'fontSize':'11px','color':'var(--text-secondary)'}),
            ]),
        ], className='filter-stats-row', style={'display':'flex','alignItems':'center','flexShrink':'0','flexWrap':'wrap','gap':'4px'}),
    ], id='filter-bar')
