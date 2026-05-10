"""
AirEka -- Callbacks : simulation meteo/polluants (chercheur + decideur).
"""
import dash
from dash import html, ctx, Input, Output, State
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timedelta
import random

from utils.aqi import aqi_color, aqi_icon, aqi_label
from utils.city import get_cities_data
from translations import t


def register_simulation_callbacks(app):
    _register(app)


def _register(app):
    def _sim_ai_block(city, base_aqi, new_aqi, variation, main_factor, pm25, no2, lang='fr'):
        """Retourne une liste avec le bloc IA simulation (vide si LLM indisponible)."""
        try:
            from services.ai_commentary import ai_simulation_insight
            text = ai_simulation_insight(city, base_aqi, new_aqi, variation, main_factor, pm25, no2, lang=lang)
            if not text:
                return []
        except Exception:
            return []
        return [html.Div([
            html.Div([
                html.I(className="fas fa-robot",
                       style={'color': '#7c3aed', 'fontSize': '14px', 'marginRight': '8px'}),
                html.Span("AI Analysis : Scenario Interpretation" if lang=='en' else "Analyse IA : Interprétation du scénario",
                          style={'fontWeight': '700', 'fontSize': '12px', 'color': 'var(--text-primary)'}),
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '8px'}),
            html.P(text, style={'fontSize': '12px', 'color': 'var(--text-secondary)',
                                'lineHeight': '1.6', 'margin': '0'}),
        ], style={
            'marginTop': '16px', 'padding': '14px 16px', 'borderRadius': '12px',
            'background': 'rgba(124,58,237,0.06)', 'border': '1px solid rgba(124,58,237,0.28)',
        })]


    # Callback pour la simulation (chercheur)



    @app.callback(
        Output('sim-city-result-container', 'children'),
        Input('sim-city-calc-btn', 'n_clicks'),
        State('sim-city-selector', 'value'),
        State('sim-city-temp', 'value'),
        State('sim-city-pm25', 'value'),
        State('sim-city-no2', 'value'),
        State('sim-city-humidity', 'value'),
        State('sim-city-wind', 'value'),
        State('store-lang', 'data'),
    )
    def run_simulation(n_clicks, city, temp, pm25, no2, humidity, wind, lang):
        CITIES_DATA = get_cities_data()
        lang = lang or 'fr'
        en = (lang == 'en')
        if not n_clicks:
            return html.Div([
                html.Div([
                    html.I(className="fas fa-info-circle", style={'fontSize': '32px', 'color': 'var(--text-muted)'})
                ], style={'textAlign': 'center', 'marginBottom': '16px'}),
                html.P("Adjust the parameters and click 'Simulate Impact'" if en else "Ajustez les paramètres et cliquez sur 'Simuler l'impact'",
                       style={'textAlign': 'center', 'color': 'var(--text-secondary)', 'fontSize': '12px'}),
                html.P("to see the effect on AQI" if en else "pour voir l'effet sur l'AQI",
                       style={'textAlign': 'center', 'color': 'var(--text-muted)', 'fontSize': '11px'})
            ], style={'padding': '40px 20px'})

        city_data = next((c for c in CITIES_DATA if c['city'] == city), CITIES_DATA[0])
        base_aqi = city_data['aqi']
        base_pm25 = city_data['pm25']
        base_no2 = city_data['no2']

        temp_impact = (temp - 26.5) * 0.6
        pm25_impact = (pm25 - base_pm25) * 0.85
        no2_impact = (no2 - base_no2) * 0.35
        humidity_impact = (humidity - 65) * 0.12
        wind_impact = (wind - 12) * -0.3

        impact_total = temp_impact + pm25_impact + no2_impact + humidity_impact + wind_impact
        new_aqi = max(20, min(300, base_aqi + impact_total))

        variation = new_aqi - base_aqi
        if variation > 20:
            trend_icon = "fa-arrow-trend-up"
            trend_color = "#ff1744"
            trend_bg = "rgba(255,23,68,0.15)"
            interpretation = "⚠️ Severe air quality degradation" if en else "⚠️ Dégradation sévère de la qualité de l'air"
            recommendation = "Emergency measures recommended: emission reduction, population alert" if en else "Mesures d'urgence recommandées : réduction des émissions, alerte populations"
        elif variation > 5:
            trend_icon = "fa-arrow-trend-up"
            trend_color = "#ff9100"
            trend_bg = "rgba(255,145,0,0.15)"
            interpretation = "📈 Slight air quality degradation" if en else "📈 Légère dégradation de la qualité de l'air"
            recommendation = "Enhanced monitoring recommended" if en else "Surveillance renforcée recommandée"
        elif variation < -20:
            trend_icon = "fa-arrow-trend-down"
            trend_color = "#00e676"
            trend_bg = "rgba(0,230,118,0.15)"
            interpretation = "✨ Significant air quality improvement" if en else "✨ Amélioration significative de la qualité de l'air"
            recommendation = "Effective policies, maintain them" if en else "Politiques efficaces - à maintenir"
        elif variation < -5:
            trend_icon = "fa-arrow-trend-down"
            trend_color = "#00d4ff"
            trend_bg = "rgba(0,212,255,0.15)"
            interpretation = "📉 Air quality improvement" if en else "📉 Amélioration de la qualité de l'air"
            recommendation = "Good practices to reinforce" if en else "Bonnes pratiques à renforcer"
        else:
            trend_icon = "fa-chart-line"
            trend_color = "#eab308"
            trend_bg = "rgba(234,179,8,0.15)"
            interpretation = "➡️ Stable air quality" if en else "➡️ Stabilité de la qualité de l'air"
            recommendation = "Maintain current measures" if en else "Maintien des mesures actuelles"

        contributions = {
            'temperature' if en else 'température': abs(temp_impact),
            'PM2.5': abs(pm25_impact),
            'NO₂': abs(no2_impact),
            'humidity' if en else 'humidité': abs(humidity_impact),
            'wind' if en else 'vent': abs(wind_impact)
        }
        main_factor = max(contributions, key=contributions.get)

        return html.Div([
            html.Div([
                html.Div([
                    html.Span("CURRENT AQI" if en else "AQI ACTUEL", style={'fontSize': '10px', 'fontWeight': '700', 'color': 'var(--text-secondary)'}),
                    html.H2(f"{base_aqi:.0f}", style={'fontSize': '36px', 'fontWeight': '800', 'margin': '0', 'color': aqi_color(base_aqi)})
                ], style={'textAlign': 'center', 'flex': '1'}),
                html.Div([
                    html.I(className=f"fas {trend_icon}", style={'fontSize': '28px', 'color': trend_color})
                ], style={'textAlign': 'center', 'flex': '0.5'}),
                html.Div([
                    html.Span("SIMULATED AQI" if en else "AQI SIMULÉ", style={'fontSize': '10px', 'fontWeight': '700', 'color': 'var(--text-secondary)'}),
                    html.H2(f"{new_aqi:.0f}", style={'fontSize': '36px', 'fontWeight': '800', 'margin': '0', 'color': aqi_color(new_aqi)})
                ], style={'textAlign': 'center', 'flex': '1'})
            ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'space-between', 'marginBottom': '20px'}),

            html.Div([
                html.Div(style={
                    'width': f'{min(100, max(0, (variation + 30) / 60 * 100))}%',
                    'height': '100%', 'background': trend_color, 'borderRadius': '99px',
                    'transition': 'width 0.5s ease'
                })
            ], style={'height': '6px', 'background': 'var(--border)', 'borderRadius': '99px', 'marginBottom': '20px'}),

            html.Div([
                html.I(className=f"fas {trend_icon}", style={'marginRight': '8px', 'color': trend_color}),
                html.Span(f"{'+' if variation > 0 else ''}{variation:.1f} points", 
                          style={'fontSize': '18px', 'fontWeight': '800', 'color': trend_color})
            ], style={'textAlign': 'center', 'marginBottom': '16px'}),

            html.Div([
                html.Div([
                    html.I(className="fas fa-chart-simple", style={'marginRight': '8px', 'color': trend_color}),
                    html.Span(interpretation, style={'fontWeight': '700', 'fontSize': '13px'})
                ], style={'marginBottom': '8px'}),
                html.Div([
                    html.I(className="fas fa-lightbulb", style={'marginRight': '8px', 'color': '#eab308'}),
                    html.Span(recommendation, style={'fontSize': '11px'})
                ], style={'marginBottom': '12px'}),
                html.Div([
                    html.I(className="fas fa-chart-line", style={'marginRight': '8px', 'color': '#ff9100'}),
                    html.Span(f"{'Main variation factor' if en else 'Principal facteur de variation'}: {main_factor}", style={'fontSize': '11px', 'fontStyle': 'italic'})
                ])
            ], style={'padding': '16px', 'background': trend_bg, 'borderRadius': '12px', 'marginBottom': '20px'}),

            html.Div([
                html.Span("CONTRIBUTION BREAKDOWN" if en else "DÉTAIL DES CONTRIBUTIONS", style={'fontSize': '10px', 'fontWeight': '700', 'color': 'var(--text-muted)', 'marginBottom': '12px', 'display': 'block'}),
                html.Div([
                    html.Div([
                        html.I(className="fas fa-thermometer-half", style={'color': '#ff1744', 'width': '24px'}),
                        html.Span("Temperature" if en else "Température", style={'flex': '1', 'fontSize': '11px'}),
                        html.Span(f"{'+' if temp_impact > 0 else ''}{temp_impact:.1f}", style={'fontWeight': '600', 'color': '#ff1744' if temp_impact > 0 else '#00e676'})
                    ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '8px'}),
                    html.Div([
                        html.I(className="fas fa-smog", style={'color': '#ff1744', 'width': '24px'}),
                        html.Span("PM2.5", style={'flex': '1', 'fontSize': '11px'}),
                        html.Span(f"{'+' if pm25_impact > 0 else ''}{pm25_impact:.1f}", style={'fontWeight': '600', 'color': '#ff1744' if pm25_impact > 0 else '#00e676'})
                    ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '8px'}),
                    html.Div([
                        html.I(className="fas fa-industry", style={'color': '#00d4ff', 'width': '24px'}),
                        html.Span("NO₂", style={'flex': '1', 'fontSize': '11px'}),
                        html.Span(f"{'+' if no2_impact > 0 else ''}{no2_impact:.1f}", style={'fontWeight': '600', 'color': '#00d4ff'})
                    ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '8px'}),
                    html.Div([
                        html.I(className="fas fa-tint", style={'color': '#00e676', 'width': '24px'}),
                        html.Span("Humidity" if en else "Humidité", style={'flex': '1', 'fontSize': '11px'}),
                        html.Span(f"{'+' if humidity_impact > 0 else ''}{humidity_impact:.1f}", style={'fontWeight': '600', 'color': '#00e676'})
                    ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '8px'}),
                    html.Div([
                        html.I(className="fas fa-wind", style={'color': '#a855f7', 'width': '24px'}),
                        html.Span("Wind" if en else "Vent", style={'flex': '1', 'fontSize': '11px'}),
                        html.Span(f"{'+' if wind_impact > 0 else ''}{wind_impact:.1f}", style={'fontWeight': '600', 'color': '#00e676'})
                    ], style={'display': 'flex', 'alignItems': 'center'})
                ], style={'padding': '12px', 'background': 'var(--bg-surface)', 'borderRadius': '10px'})
            ]),

            # ── Bloc IA simulation ──────────────────────────────────────
            *_sim_ai_block(city, base_aqi, new_aqi, variation, main_factor, pm25, no2, lang=lang)
        ])


    # Callback pour afficher/masquer la barre de filtres


    @app.callback(
        Output('sim-city-temp-value', 'children'),
        Output('sim-city-pm25-value', 'children'),
        Output('sim-city-no2-value', 'children'),
        Output('sim-city-humidity-value', 'children'),
        Output('sim-city-wind-value', 'children'),
        Input('sim-city-temp', 'value'),
        Input('sim-city-pm25', 'value'),
        Input('sim-city-no2', 'value'),
        Input('sim-city-humidity', 'value'),
        Input('sim-city-wind', 'value')
    )
    def update_sim_slider_values(temp, pm25, no2, humidity, wind):
        return f"{temp:.1f}°C", f"{pm25:.0f} µg/m³", f"{no2:.0f} µg/m³", f"{humidity:.0f}%", f"{wind:.0f} km/h"


    @app.callback(
        Output('sim-city-result', 'children'),
        Output('sim-city-result', 'style'),
        Input('sim-city-calc-btn', 'n_clicks'),
        State('sim-city-selector', 'value'),
        State('sim-city-temp', 'value'),
        State('sim-city-pm25', 'value'),
        State('sim-city-no2', 'value'),
        State('sim-city-humidity', 'value'),
        State('sim-city-wind', 'value'),
        State('store-lang', 'data'),
    )
    def calculate_city_simulation(n_clicks, city, temp, pm25, no2, humidity, wind, lang):
        CITIES_DATA = get_cities_data()
        lang = lang or 'fr'
        if not n_clicks:
            return dash.no_update, {'display': 'none'}

        city_data = next((c for c in CITIES_DATA if c['city'] == city), CITIES_DATA[0])
        base_aqi = city_data['aqi']

        temp_impact = (temp - 26.5) * 0.3
        pm25_impact = (pm25 - city_data['pm25']) * 0.5
        no2_impact = (no2 - city_data['no2']) * 0.4
        humidity_impact = (humidity - 65) * 0.1
        wind_impact = (wind - 12) * -0.2

        impact = temp_impact + pm25_impact + no2_impact + humidity_impact + wind_impact
        new_aqi = max(20, min(300, base_aqi + impact))
        diff = new_aqi - base_aqi

        result = html.Div([
            html.Div([
                html.I(className="fas fa-chart-line", style={'color': '#ff9100', 'marginRight': '8px'}),
                html.Span(t('sim_result_title', lang), style={'fontWeight': '700', 'fontSize': '13px'})
            ], style={'marginBottom': '12px'}),
            html.Div([
                html.Div([
                    html.Span(('Current AQI:' if lang=='en' else 'AQI actuel:'), style={'color': 'var(--text-secondary)'}),
                    html.Span(f"{base_aqi:.0f}", style={'fontSize': '24px', 'fontWeight': '800', 'color': aqi_color(base_aqi), 'marginLeft': '12px'})
                ], style={'marginBottom': '8px'}),
                html.Div([
                    html.Span(t('sim_aqi_label', lang), style={'color': 'var(--text-secondary)'}),
                    html.Span(f"{new_aqi:.0f}", style={'fontSize': '24px', 'fontWeight': '800', 'color': aqi_color(new_aqi), 'marginLeft': '12px'})
                ], style={'marginBottom': '12px'}),
                html.Div([
                    html.I(className="fas fa-arrow-trend-up" if diff > 0 else "fas fa-arrow-trend-down", 
                           style={'marginRight': '8px', 'color': '#ff1744' if diff > 0 else '#00e676'}),
                    html.Span(f"{'+' if diff > 0 else ''}{diff:.1f} points", 
                              style={'fontWeight': '700', 'color': '#ff1744' if diff > 0 else '#00e676'})
                ], style={'marginBottom': '8px'}),
                html.Div([
                    html.I(className="fas fa-info-circle", style={'marginRight': '8px', 'color': 'var(--text-muted)'}),
                    html.Small(t('sim_based_on', lang), style={'color': 'var(--text-muted)'})
                ])
            ], style={'padding': '12px', 'background': 'var(--bg-surface)', 'borderRadius': '12px'})
        ])

        return result, {'display': 'block', 'marginTop': '16px'}


    # Callback pour le rendu de la page — se déclenche sur URL, user ET langue pour tout traduire


    @app.callback(
        Output('sim-temp-value', 'children'),
        Output('sim-pm25-value', 'children'),
        Output('sim-humidity-value', 'children'),
        Output('sim-wind-value', 'children'),
        Input('sim-temp', 'value'),
        Input('sim-pm25', 'value'),
        Input('sim-humidity', 'value'),
        Input('sim-wind', 'value')
    )
    def update_slider_values(temp, pm25, humidity, wind):
        return f"{temp:.1f}°C", f"{pm25:.0f} µg/m³", f"{humidity:.0f}%", f"{wind:.0f} km/h"


    @app.callback(
        Output('comparison-results', 'children'),
        Output('comparison-results', 'style'),
        Input('compare-btn', 'n_clicks'),
        State('compare-city1', 'value'),
        State('compare-city2', 'value'),
        State('store-lang', 'data'),
    )
    def update_comparison(n_clicks, city1, city2, lang):
        CITIES_DATA = get_cities_data()
        lang = lang or 'fr'
        if not n_clicks:
            return dash.no_update, {'display': 'none'}

        city1_data = next((c for c in CITIES_DATA if c['city'] == city1), CITIES_DATA[0])
        city2_data = next((c for c in CITIES_DATA if c['city'] == city2), CITIES_DATA[0])

        weather1 = {'temp': 26.5, 'wind': 12, 'humidity': 65}
        weather2 = {'temp': 27.2, 'wind': 14, 'humidity': 72}

        # ── Interprétation ───────────────────────────────────────────────
        diff_aqi  = city1_data['aqi'] - city2_data['aqi']
        more_poll = city1 if diff_aqi > 0 else city2
        less_poll = city2 if diff_aqi > 0 else city1
        abs_diff  = abs(diff_aqi)
        diff_pm25 = round(city1_data['pm25'] - city2_data['pm25'], 1)

        en = (lang == 'en')
        if abs_diff >= 50:
            sev_msg = f"critical difference of {abs_diff:.0f} AQI pts" if en else f"différence critique de {abs_diff:.0f} pts AQI"
            sev_col = '#ff1744'; sev_ico = 'fa-triangle-exclamation'
        elif abs_diff >= 20:
            sev_msg = f"significant difference of {abs_diff:.0f} AQI pts" if en else f"différence significative de {abs_diff:.0f} pts AQI"
            sev_col = '#ff9100'; sev_ico = 'fa-exclamation-circle'
        elif abs_diff > 0:
            sev_msg = f"moderate difference of {abs_diff:.0f} AQI pts" if en else f"différence modérée de {abs_diff:.0f} pts AQI"
            sev_col = '#eab308'; sev_ico = 'fa-info-circle'
        else:
            sev_msg = "similar air quality between the two cities" if en else "qualité d'air similaire entre les deux villes"
            sev_col = '#00e676'; sev_ico = 'fa-check-circle'

        max_aqi = max(city1_data['aqi'], city2_data['aqi'])
        if max_aqi > 150:
            eco = (["🌾 Agriculture: possible yield reduction (PM2.5 on crops).",
                    "🐄 Livestock: respiratory stress on cattle, risk of losses.",
                    "🏭 Industry: higher maintenance costs (SO₂/NO₂ corrosion).",
                    "🏥 Public health: estimated increase in respiratory hospitalizations (+20–30%)."]
                   if en else
                   ["🌾 Agriculture : réduction des rendements possible (PM2.5 sur cultures).",
                    "🐄 Élevage : stress respiratoire sur le bétail, risque de pertes.",
                    "🏭 Industrie : hausse des coûts de maintenance (corrosion SO₂/NO₂).",
                    "🏥 Santé publique : hausse estimée des hospitalisations respiratoires (+20–30%)."])
        elif max_aqi > 100:
            eco = (["🌿 Agriculture: slight reduction in photosynthesis (O₃ excess).",
                    "🚶 Tourism: negative impact on outdoor attractiveness.",
                    "⚙️ Outdoor productivity: estimated 5–10% decrease."]
                   if en else
                   ["🌿 Agriculture : légère réduction de la photosynthèse (excès d'O₃).",
                    "🚶 Tourisme : impact négatif sur l'attractivité extérieure.",
                    "⚙️ Productivité extérieure : baisse estimée 5–10%."])
        else:
            eco = (["✅ Low economic impact. Favorable conditions for agriculture and tourism."]
                   if en else
                   ["✅ Faible impact économique. Conditions favorables à l'agriculture et au tourisme."])

        interp = html.Div([
            html.Div([
                html.I(className=f"fas {sev_ico}",
                       style={'color': sev_col, 'marginRight': '10px', 'fontSize': '15px'}),
                html.Span("Interpretation & Economic Impacts" if en else "Interprétation & impacts économiques",
                          style={'fontWeight': '700', 'fontSize': '13px'})
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '12px'}),
            html.Div([
                html.I(className="fas fa-arrow-right",
                       style={'color': sev_col, 'marginRight': '8px', 'fontSize': '11px'}),
                html.Span(f"{more_poll} {'is more exposed than' if en else 'est plus exposée que'} {less_poll} : {sev_msg}.",
                          style={'fontSize': '12px', 'fontWeight': '600', 'color': 'var(--text-primary)'})
            ], style={'marginBottom': '8px'}),
            html.Div([
                html.I(className="fas fa-smog",
                       style={'color': '#ff1744', 'marginRight': '8px', 'fontSize': '11px'}),
                html.Span(f"{'PM2.5 gap' if en else 'Écart PM2.5'}: {'+' if diff_pm25 > 0 else ''}{diff_pm25} µg/m³ ({city1} vs {city2}).",
                          style={'fontSize': '11px', 'color': 'var(--text-secondary)'})
            ], style={'marginBottom': '10px'}),
            html.Div([
                html.Div([
                    html.I(className="fas fa-briefcase",
                           style={'color': '#a855f7', 'marginRight': '6px', 'fontSize': '10px'}),
                    html.Span(('Estimated economic impacts:' if lang=='en' else 'Impacts économiques estimés :'),
                              style={'fontSize': '11px', 'fontWeight': '700',
                                     'color': 'var(--text-secondary)'})
                ], style={'marginBottom': '6px'}),
                *[html.Div(e, style={'fontSize': '11px', 'color': 'var(--text-secondary)',
                                      'marginBottom': '3px', 'paddingLeft': '16px'})
                  for e in eco]
            ])
        ], style={'padding': '14px', 'borderRadius': '14px', 'marginTop': '16px',
                  'background': f'{sev_col}08', 'border': f'2px solid {sev_col}40'})

        results = html.Div([
            html.H4(f"Comparaison : {city1} vs {city2}",
                    style={'marginBottom': '16px', 'fontWeight': '800'}),
            html.Div([
                html.Div([
                    html.H5(city1, style={'color': aqi_color(city1_data['aqi']),
                                           'marginBottom': '12px', 'fontWeight': '800'}),
                    *[html.Div([html.I(className=f"fas {ic}", style={'width': '22px', 'color': co}),
                                html.Span(lbl, style={'fontSize': '12px'})],
                               style={'marginBottom': '7px', 'display': 'flex', 'alignItems': 'center'})
                      for ic, co, lbl in [
                          ('fa-chart-line', aqi_color(city1_data['aqi']),
                           f"AQI: {city1_data['aqi']} : {aqi_label(city1_data['aqi'])}"),
                          ('fa-smog', '#ff1744', f"PM2.5: {city1_data['pm25']} µg/m³"),
                          ('fa-industry', '#00d4ff', f"NO₂: {city1_data['no2']} µg/m³"),
                          ('fa-thermometer-half', '#ff9100', f"Temp: {weather1['temp']}°C"),
                          ('fa-wind', '#00e676', f"{t('wind_label', lang)}: {weather1['wind']} km/h"),
                          ('fa-tint', '#00d4ff', f"{t('humidity_label', lang)}: {weather1['humidity']}%"),
                      ]]
                ], style={'flex': '1', 'padding': '16px', 'borderRadius': '16px',
                          'background': f"{aqi_color(city1_data['aqi'])}10",
                          'border': f'2px solid {aqi_color(city1_data["aqi"])}40'}),
                html.Div([
                    html.H5(city2, style={'color': aqi_color(city2_data['aqi']),
                                           'marginBottom': '12px', 'fontWeight': '800'}),
                    *[html.Div([html.I(className=f"fas {ic}", style={'width': '22px', 'color': co}),
                                html.Span(lbl, style={'fontSize': '12px'})],
                               style={'marginBottom': '7px', 'display': 'flex', 'alignItems': 'center'})
                      for ic, co, lbl in [
                          ('fa-chart-line', aqi_color(city2_data['aqi']),
                           f"AQI: {city2_data['aqi']} : {aqi_label(city2_data['aqi'])}"),
                          ('fa-smog', '#ff1744', f"PM2.5: {city2_data['pm25']} µg/m³"),
                          ('fa-industry', '#00d4ff', f"NO₂: {city2_data['no2']} µg/m³"),
                          ('fa-thermometer-half', '#ff9100', f"Temp: {weather2['temp']}°C"),
                          ('fa-wind', '#00e676', f"{t('wind_label', lang)}: {weather2['wind']} km/h"),
                          ('fa-tint', '#00d4ff', f"{t('humidity_label', lang)}: {weather2['humidity']}%"),
                      ]]
                ], style={'flex': '1', 'padding': '16px', 'borderRadius': '16px',
                          'background': f"{aqi_color(city2_data['aqi'])}10",
                          'border': f'2px solid {aqi_color(city2_data["aqi"])}40'}),
            ], style={'display': 'flex', 'gap': '16px'}),
            interp,
        ], className='anim-fade-up')

        return results, {'display': 'block', 'marginTop': '20px'}


    @app.callback(
        Output('comparison-ai-block', 'children'),
        Input('compare-btn', 'n_clicks'),
        State('compare-city1', 'value'),
        State('compare-city2', 'value'),
        State('store-lang', 'data'),
        prevent_initial_call=True,
    )
    def update_comparison_ai(n_clicks, city1, city2, lang):
        """Charge l'analyse IA séparément pour ne pas bloquer l'affichage des données."""
        if not n_clicks or not city1 or not city2:
            return dash.no_update
        lang = lang or 'fr'
        en = (lang == 'en')
        try:
            from services.ai_commentary import ai_comparison as _ai_cmp
            CITIES_DATA = get_cities_data()
            c1 = next((c for c in CITIES_DATA if c['city'] == city1), {})
            c2 = next((c for c in CITIES_DATA if c['city'] == city2), {})
            ai_text = _ai_cmp(
                city1, c1.get('aqi', 0), c1.get('pm25', 0), c1.get('no2', 0),
                city2, c2.get('aqi', 0), c2.get('pm25', 0), c2.get('no2', 0),
                lang=lang
            )
        except Exception:
            ai_text = ""
        if not ai_text:
            return dash.no_update
        return html.Div([
            html.Div([
                html.I(className="fas fa-robot",
                       style={'color': '#7c3aed', 'marginRight': '8px', 'fontSize': '13px'}),
                html.Span("AI Analysis : Health & Pollution Expert" if en else "Analyse IA : Expert santé & pollution",
                          style={'fontWeight': '700', 'fontSize': '12px', 'color': '#7c3aed'})
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '8px'}),
            html.P(ai_text, style={'fontSize': '12px', 'lineHeight': '1.7', 'color': 'var(--text-primary)',
                                   'margin': '0', 'whiteSpace': 'pre-wrap'})
        ], style={
            'padding': '12px 14px', 'borderRadius': '10px', 'marginTop': '12px',
            'background': 'rgba(124,58,237,0.06)', 'border': '1.5px solid rgba(124,58,237,0.25)'
        })


    @app.callback(
        Output('sim-result', 'children'),
        Output('sim-result', 'style'),
        Input('sim-calc-btn', 'n_clicks'),
        State('trend-city-selector', 'value'),
        State('sim-temp', 'value'),
        State('sim-pm25', 'value'),
        State('sim-humidity', 'value'),
        State('sim-wind', 'value'),
        State('store-lang', 'data'),
    )
    def calculate_simulation(n_clicks, city, temp, pm25, humidity, wind, lang):
        CITIES_DATA = get_cities_data()
        lang = lang or 'fr'
        if not n_clicks:
            return dash.no_update, {'display': 'none'}

        city_data = next((c for c in CITIES_DATA if c['city'] == city), CITIES_DATA[0])
        base_aqi = city_data['aqi']

        temp_impact = (temp - 26.5) * 0.3
        pm25_impact = (pm25 - city_data['pm25']) * 0.5
        humidity_impact = (humidity - 65) * 0.1
        wind_impact = (wind - 12) * -0.2

        impact = temp_impact + pm25_impact + humidity_impact + wind_impact
        new_aqi = max(20, min(300, base_aqi + impact))

        result = html.Div([
            html.Div([
                html.I(className="fas fa-chart-line", style={'color': '#ff9100', 'marginRight': '8px'}),
                html.Span(t('sim_result_title', lang), style={'fontWeight': '700', 'fontSize': '13px'})
            ], style={'marginBottom': '12px'}),

            html.Div([
                html.Div([
                    html.Span(('Current AQI:' if lang=='en' else 'AQI actuel:'), style={'color': 'var(--text-secondary)', 'fontSize': '13px'}),
                    html.Span(f"{base_aqi:.0f}", style={'fontSize': '28px', 'fontWeight': '800', 'color': aqi_color(base_aqi), 'marginLeft': '12px'})
                ], style={'marginBottom': '12px'}),

                html.Div([
                    html.Span(t('sim_aqi_label', lang), style={'color': 'var(--text-secondary)', 'fontSize': '13px'}),
                    html.Span(f"{new_aqi:.0f}", style={'fontSize': '28px', 'fontWeight': '800', 'color': aqi_color(new_aqi), 'marginLeft': '12px'})
                ], style={'marginBottom': '16px'}),

                html.Div([
                    html.I(className="fas fa-arrow-trend-up" if impact > 0 else "fas fa-arrow-trend-down", 
                           style={'marginRight': '8px', 'color': '#ff1744' if impact > 0 else '#00e676'}),
                    html.Span(f"{'+' if impact > 0 else ''}{impact:.1f} points", 
                              style={'fontWeight': '700', 'color': '#ff1744' if impact > 0 else '#00e676'})
                ], style={'marginBottom': '12px'}),

                html.Div([
                    html.I(className="fas fa-info-circle", style={'marginRight': '8px', 'color': 'var(--text-muted)'}),
                    html.Small(('Simulation based on parameter variations' if lang=='en' else 'Simulation basée sur les variations des paramètres'), style={'color': 'var(--text-muted)'})
                ])
            ], style={'padding': '12px', 'background': 'var(--bg-surface)', 'borderRadius': '12px'})
        ])

        return result, {'display': 'block', 'marginTop': '20px'}

    # Callback pour la déconnexion


