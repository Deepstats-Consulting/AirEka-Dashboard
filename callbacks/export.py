"""
AirEka -- Callbacks : export (PDF, CSV, JSON).
"""
import io
import dash
from dash import html, dcc, Input, Output
from datetime import datetime
import os

from utils.city import get_cities_data


def register_export_callbacks(app):
    _register(app)


def _register(app):
    @app.callback(
        Output('pdf-download-status', 'children'),
        Input('btn-export-pdf', 'n_clicks'),
        prevent_initial_call=True
    )
    def generate_pdf(n_clicks):
        if not n_clicks:
            return dash.no_update

        CITIES_DATA = get_cities_data()
        from pages.decision.pages import get_region_stats
        region_stats = get_region_stats()

        try:
            from reports.decision_report import generate_decision_report
            pdf_bytes = generate_decision_report(CITIES_DATA, region_stats)
        except Exception as e:
            print(f"[AirEka PDF] Erreur génération : {e}")
            try:
                pdf_bytes = _generate_pdf_fallback(region_stats)
            except Exception as e2:
                return html.Span([
                    html.I(className="fas fa-times-circle", style={'color': '#ff1744', 'marginRight': '6px'}),
                    f"Erreur PDF : {e2}"
                ], style={'fontSize': '11px', 'color': '#ff1744'})

        filename = f"AirEka_Rapport_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        import tempfile
        temp_path = os.path.join(tempfile.gettempdir(), filename)
        with open(temp_path, 'wb') as f:
            f.write(pdf_bytes)
        import webbrowser
        webbrowser.open(temp_path)
        return html.Span([
            html.I(className="fas fa-check-circle", style={'color': '#00e676', 'marginRight': '6px'}),
            f"PDF généré : {filename}"
        ], style={'fontSize': '11px', 'color': '#00e676'})


    def _generate_pdf_fallback(region_stats: dict) -> bytes:
        """PDF de secours (reportlab basique) si pdf_generator.py est absent."""
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors as rl_colors

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        title_style = ParagraphStyle('T', parent=styles['Heading1'], fontSize=20,
                                      textColor=rl_colors.HexColor('#00d4ff'))
        story.append(Paragraph("AirEka : Rapport Qualité de l'Air", title_style))
        story.append(Paragraph(f"Généré le {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                                styles['Normal']))
        story.append(Spacer(1, 20))

        CITIES_DATA = get_cities_data()
        national_aqi = round(sum(c['aqi'] for c in CITIES_DATA) / len(CITIES_DATA), 1)
        story.append(Paragraph(f"AQI national moyen : {national_aqi:.0f}", styles['Normal']))
        story.append(Spacer(1, 10))

        table_data = [['Rang', 'Région', 'AQI moyen']]
        for i, (reg, stats) in enumerate(sorted(region_stats.items(),
                                                 key=lambda x: x[1]['aqi_avg'],
                                                 reverse=True), 1):
            table_data.append([str(i), reg, f"{stats['aqi_avg']:.0f}"])

        t = Table(table_data, colWidths=[60, 150, 80])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), rl_colors.HexColor('#1e293b')),
            ('TEXTCOLOR',  (0, 0), (-1, 0), rl_colors.white),
            ('GRID',       (0, 0), (-1, -1), 0.5, rl_colors.grey),
            ('FONTNAME',   (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN',      (0, 0), (-1, -1), 'CENTER'),
        ]))
        story.append(t)
        doc.build(story)
        buf.seek(0)
        return buf.getvalue()


    # ── 7. Onglet actif — bouton nav cliqué ─────────────────────────────


    @app.callback(
        Output('download-csv-data', 'data'),
        Output('download-status', 'children'),
        Input('btn-download-csv', 'n_clicks'),
        prevent_initial_call=True,
    )
    def download_csv(n):
        if not n:
            return dash.no_update, dash.no_update
        CITIES_DATA = get_cities_data()
        import csv, io as _io
        buf = _io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(['city', 'region', 'lat', 'lon', 'aqi', 'pm25', 'pm10',
                         'no2', 'so2', 'o3', 'trend'])
        for c in CITIES_DATA:
            writer.writerow([
                c['city'], c['region'], c['lat'], c['lon'],
                c['aqi'], c['pm25'], c['pm10'],
                c['no2'], c.get('so2', ''), c.get('o3', ''), c.get('trend', '')
            ])
        filename = f"aireka_data_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        return (dcc.send_string(buf.getvalue(), filename),
                html.Span([html.I(className="fas fa-check-circle",
                                   style={'color': '#00e676', 'marginRight': '6px'}),
                           f"CSV téléchargé : {filename}"],
                          style={'color': '#00e676'}))


    @app.callback(
        Output('download-json-data', 'data'),
        Input('btn-download-json', 'n_clicks'),
        prevent_initial_call=True,
    )
    def download_json(n):
        if not n:
            return dash.no_update
        CITIES_DATA = get_cities_data()
        import json as _json
        data = [{k: v for k, v in c.items() if k != 'color'} for c in CITIES_DATA]
        payload = _json.dumps({'source': 'AirEka', 'generated': datetime.now().isoformat(),
                               'cities': data}, ensure_ascii=False, indent=2)
        filename = f"aireka_data_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
        return dcc.send_string(payload, filename)


    # ════════════════════════════════════════════════════════════════
    # CALLBACK — Alertes hebdomadaires Décideur
    # ════════════════════════════════════════════════════════════════


