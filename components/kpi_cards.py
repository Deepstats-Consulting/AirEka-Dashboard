"""
AirEka — KPI cards row (5 cards: national AQI, PM2.5, NO2, cities, ML).
"""

from dash import html
from utils.aqi import trend_span
from utils.city import get_cities_data, get_national_stats
from translations import t


def make_kpi_cards(lang='fr'):
    # Données dynamiques
    nat = get_national_stats()
    n_cities = nat.get('cities_count') or len(get_cities_data())
    trend_aqi  = nat.get('trend_aqi', 0.0)
    trend_pm25 = nat.get('trend_pm25', 0.0)
    # Performance ML
    ml_pct = 94.7
    try:
        from api.client import load_model_info
        info = load_model_info()
        r2 = info.get('aqi_global', {}).get('r2_test')
        if r2 is not None:
            ml_pct = round(max(0, min(100, r2 * 100)), 1)
    except Exception:
        pass
    kpis = [
        (t('kpi_national_aqi', lang), f"{nat['aqi']:.0f}",  'AQI',    trend_aqi,  '#ff9100',       'fa-chart-line', min(nat['aqi'] / 3, 100)),
        (t('kpi_pm25', lang),         f"{nat['pm25']:.1f}", 'µg/m³',  trend_pm25, 'var(--red)',     'fa-smog',       min(nat['pm25'] / 1.5, 100)),
        (t('kpi_no2', lang),          f"{nat['no2']:.1f}",  'µg/m³',  0,          'var(--cyan)',    'fa-industry',   min(nat['no2'] / 1.5, 100)),
        (t('kpi_cities', lang),       f"{n_cities}",        '/ 10 rég.', 0,        'var(--green)',  'fa-city',       min(n_cities / 40 * 100, 100)),
        (t('kpi_ml', lang),           f"{ml_pct:.1f}",      '%',      0,          'var(--purple)', 'fa-brain',      ml_pct),
    ]
    cards = []
    for label, val, unit, trend, accent, icon, bar_pct in kpis:
        cards.append(html.Div([
            html.Div([
                html.I(className=f"fas {icon}", style={'color': accent, 'fontSize': '16px'}),
                trend_span(trend) if trend != 0 else html.Span()
            ], style={'display':'flex','justifyContent':'space-between','alignItems':'flex-start','marginBottom':'10px'}),
            html.Div([
                html.Span(val, style={'fontSize':'26px','fontWeight':'800','letterSpacing':'-0.03em','color':'var(--text-primary)','lineHeight':'1'}),
                html.Span(f' {unit}', style={'fontSize':'12px','color':'var(--text-secondary)','marginLeft':'3px'}) if unit else None,
            ], style={'marginBottom':'4px'}),
            html.P(label, className='kpi-label', style={'marginBottom':'10px'}),
            html.Div(html.Div(style={'width':f'{min(bar_pct,100):.0f}%','height':'100%','background':accent,'borderRadius':'99px'}),
                     className='kpi-bar')
        ], className='kpi-card', style={'--kpi-accent': accent}))
    return html.Div(cards, className='stagger', style={
        'display':'grid','gridTemplateColumns':'repeat(5,1fr)','gap':'12px','marginBottom':'16px'
    })
