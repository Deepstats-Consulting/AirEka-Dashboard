"""
AirEka — Ranking widget (top N cities by AQI).
"""

from dash import html
from utils.aqi import aqi_color
from utils.city import get_cities_data


def make_ranking(limit=10):
    CITIES_DATA = get_cities_data()
    top = sorted(CITIES_DATA, key=lambda x: x['aqi'], reverse=True)[:limit]
    rows = []
    for i, c in enumerate(top, 1):
        col = c.get('color') or aqi_color(c['aqi'])
        pct = min(c['aqi'] / 300 * 100, 100)
        rows.append(html.Div([
            html.Span(f'{i:02d}', className='rank-num'),
            html.Span(c['city'], className='rank-name'),
            html.Span(c['region'], className='rank-region'),
            html.Div(html.Div(style={'width':f'{pct:.0f}%','height':'100%','background':col,'borderRadius':'99px'}),
                     className='rank-bar-wrap'),
            html.Span(str(c['aqi']), className='rank-val', style={'color': col}),
        ], className='rank-row'))
    return html.Div(rows)
