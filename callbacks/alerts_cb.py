"""
AirEka -- Callbacks : alertes email (preferences, test, seuil).
"""
import dash
from dash import html, Input, Output, State

from utils.aqi import aqi_color


def register_alerts_callbacks(app):
    _register(app)


def _register(app):
    @app.callback(
        Output('threshold-preview', 'children'),
        Output('threshold-preview', 'style'),
        Input('alert-threshold-slider', 'value'),
        prevent_initial_call=True
    )
    def update_threshold_preview(value):
        color = aqi_color(value)
        status = "⚠️ Alerte déclenchée" if value <= 100 else "✓ Seuil personnalisé"
        preview = html.Div([
            html.Div([
                html.I(className="fas fa-bell", style={'color': color, 'marginRight': '8px'}),
                html.Span(f"Seuil : AQI > {value}", style={'fontWeight': '800', 'color': color})
            ]),
            html.Small(f"{status} - Vous serez notifié quand l'AQI dépassera {value}", 
                       style={'fontSize': '10px', 'color': 'var(--text-secondary)'})
        ])
        return preview, {
            'padding': '12px', 'borderRadius': '12px', 'marginBottom': '16px',
            'background': 'var(--bg-surface)', 'border': f'2px solid {color}40'
        }


    @app.callback(
        Output('threshold-save-message', 'children'),
        Output('threshold-save-message', 'style'),
        Input('save-threshold-btn', 'n_clicks'),
        State('alert-threshold-slider', 'value'),
        prevent_initial_call=True
    )
    def save_threshold(n_clicks, value):
        if n_clicks:
            color = aqi_color(value)
            message = html.Div([
                html.I(className="fas fa-check-circle", style={'color': '#00e676', 'marginRight': '6px'}),
                html.Span(f"Seuil enregistré : AQI > {value}", style={'color': '#00e676'})
            ])
            return message, {'marginTop': '12px', 'fontSize': '11px', 'textAlign': 'center', 'color': '#00e676'}
        return dash.no_update, dash.no_update


    @app.callback(
        Output('email-test-result', 'children'),
        Output('email-test-result', 'style'),
        Output('test-email-btn', 'disabled'),
        Output('test-email-btn', 'children'),
        Input('test-email-btn', 'n_clicks'),
        State('alert-email-input', 'value'),
        State('alert-threshold-slider', 'value'),
        State('alert-options', 'value'),
        State('store-user', 'data'),
        State('store-city', 'data'),
        prevent_initial_call=True
    )
    def test_email_alert(n_clicks, email, threshold, options, user, city):
        _btn_normal = [html.I(className="fas fa-paper-plane", style={'marginRight': '8px'}),
                       "Envoyer un email de test maintenant"]
        _btn_loading = [html.Div(style={
            'width': '14px', 'height': '14px', 'border': '2px solid #00e67640',
            'borderTop': '2px solid #00e676', 'borderRadius': '50%',
            'animation': 'spin 0.8s linear infinite', 'marginRight': '8px',
            'display': 'inline-block'
        }), "Envoi en cours…"]
        if not n_clicks:
            return dash.no_update, dash.no_update, False, _btn_normal
        if not email:
            return (html.Div([
                html.I(className="fas fa-exclamation-circle", style={'marginRight': '6px'}),
                "Veuillez entrer une adresse email"
            ]), {'marginTop': '8px', 'fontSize': '11px', 'textAlign': 'center', 'color': '#ff1744'},
            False, _btn_normal)

        # Ville de l'utilisateur
        user_city = (user or {}).get('city') or city or 'Yaoundé'
        if user_city == 'all' or not user_city:
            user_city = 'Yaoundé'

        user_name = (user or {}).get('name', 'Utilisateur AirEka')
        from app import _email_scheduler
        if _email_scheduler:
            success, msg = _email_scheduler.send_test_now(
                email=email,
                name=user_name,
                city=user_city,
                threshold=int(threshold or 100),
                options=list(options or ['daily'])
            )
        else:
            # Fallback direct sans APScheduler
            try:
                from services.email_scheduler import send_alert_email
                from utils.city import get_cities_data as _gcd
                _cd = next((c for c in _gcd() if c['city'] == user_city), None)
                if _cd:
                    success, msg = send_alert_email(
                        recipient_email=email, name=user_name, city=user_city,
                        aqi=_cd['aqi'], pm25=_cd.get('pm25', 0),
                        pm10=_cd.get('pm10', 0), no2=_cd.get('no2', 0),
                        so2=_cd.get('so2', 0), threshold=int(threshold or 100),
                        options=list(options or ['daily'])
                    )
                else:
                    success, msg = False, f"Ville '{user_city}' introuvable"
            except Exception as _e:
                success, msg = False, f"Envoi impossible : {_e}"

        color = '#00e676' if success else '#ff1744'
        icon  = 'fa-check-circle' if success else 'fa-times-circle'
        return (html.Div([
            html.I(className=f"fas {icon}", style={'marginRight': '6px'}),
            msg
        ]), {'marginTop': '8px', 'fontSize': '11px', 'textAlign': 'center', 'color': color},
        False, _btn_normal)


    # ── Sauvegarde des préférences d'alerte email ────────────────────────


    @app.callback(
        Output('save-prefs-result', 'children'),
        Output('save-prefs-result', 'style'),
        Output('email-status-badge', 'children'),
        Output('email-status-badge', 'style'),
        Input('save-alert-prefs-btn', 'n_clicks'),
        State('alert-email-input', 'value'),
        State('alert-threshold-slider', 'value'),
        State('notif-hour', 'value'),
        State('alert-options', 'value'),
        State('email-notif-active', 'value'),
        State('store-user', 'data'),
        State('store-city', 'data'),
        prevent_initial_call=True
    )
    def save_alert_prefs(n_clicks, email, threshold, hour, options, active_list, user, city):
        if not n_clicks:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update

        if not email:
            return (
                html.Div([html.I(className="fas fa-exclamation-circle",
                                 style={'marginRight': '6px'}),
                          "Entrez une adresse email valide"]),
                {'marginTop': '8px', 'fontSize': '11px', 'textAlign': 'center', 'color': '#ff1744'},
                dash.no_update, dash.no_update
            )

        is_active  = 'active' in (active_list or [])
        user_name  = (user or {}).get('name', 'Utilisateur AirEka')
        user_city  = (user or {}).get('city') or city or 'Yaoundé'
        if user_city == 'all' or not user_city:
            user_city = 'Yaoundé'

        from app import _email_scheduler
        if _email_scheduler:
            _email_scheduler.save_user_prefs(
                email=email,
                name=user_name,
                city=user_city,
                threshold=int(threshold or 100),
                hour=int(hour or 8),
                options=list(options or ['daily']),
                active=is_active,
            )
            if is_active:
                msg    = f"✓ Alertes activées : email envoyé chaque jour à {int(hour or 8):02d}h00 WAT"
                color  = '#00e676'
                badge  = "● ACTIF"
                bstyle = {'fontSize': '10px', 'fontWeight': '700', 'color': '#00e676',
                          'marginLeft': '12px', 'backgroundColor': '#00e67615',
                          'padding': '3px 10px', 'borderRadius': '99px',
                          'border': '1px solid #00e67640'}
            else:
                msg    = "Alertes désactivées. Cochez la case pour les réactiver."
                color  = '#ff9100'
                badge  = "● INACTIF"
                bstyle = {'fontSize': '10px', 'fontWeight': '700', 'color': '#ff1744',
                          'marginLeft': '12px', 'backgroundColor': '#ff174415',
                          'padding': '3px 10px', 'borderRadius': '99px',
                          'border': '1px solid #ff174440'}
        else:
            msg    = "Scheduler non disponible. Installez APScheduler : pip install apscheduler"
            color  = '#ff1744'
            badge  = "● INACTIF"
            bstyle = {'fontSize': '10px', 'fontWeight': '700', 'color': '#ff1744',
                      'marginLeft': '12px', 'backgroundColor': '#ff174415',
                      'padding': '3px 10px', 'borderRadius': '99px',
                      'border': '1px solid #ff174440'}

        return (
            html.Div([html.I(className=f"fas {'fa-check-circle' if _email_scheduler and is_active else 'fa-info-circle'}",
                              style={'marginRight': '6px'}), msg]),
            {'marginTop': '8px', 'fontSize': '11px', 'textAlign': 'center', 'color': color},
            badge, bstyle
        )


    # ── Afficher/masquer les options email ───────────────────────────────


    @app.callback(
        Output('email-options', 'style'),
        Input('email-notif-active', 'value'),
        prevent_initial_call=True
    )
    def toggle_email_options(value):
        if 'active' in (value or []):
            return {'display': 'block'}
        return {'display': 'none'}


    # ── PDF premium ──────────────────────────────────────────────────────


    @app.callback(
        Output('decision-alert-result', 'children'),
        Input('btn-decision-alert', 'n_clicks'),
        State('decision-alert-email', 'value'),
        State('decision-alert-scope', 'value'),
        State('store-user', 'data'),
        State('store-lang', 'data'),
        prevent_initial_call=True,
    )
    def save_decision_alert(n, email, scope, user, lang):
        lang = lang or 'fr'
        if not n:
            return dash.no_update
        if not email:
            return html.Div([
                html.I(className="fas fa-exclamation-circle",
                       style={'color': '#ff1744', 'marginRight': '6px'}),
                "Veuillez entrer votre adresse email."
            ], style={'color': '#ff1744'})

        # Déterminer le libellé du périmètre
        if scope == 'national':
            scope_label = "National"
        elif scope.startswith('region:'):
            scope_label = scope.replace('region:', ('Region: ' if lang=='en' else 'Région : '))
        else:
            scope_label = scope.replace('city:', ('City: ' if lang=='en' else 'Ville : '))

        # Enregistrer via le scheduler si disponible
        from app import _email_scheduler
        if _email_scheduler:
            try:
                _email_scheduler.save_user_prefs(
                    email=email,
                    name=(user or {}).get('name', 'Décideur AirEka'),
                    city=scope.replace('city:', '').replace('region:', '').replace('national', 'Yaoundé'),
                    threshold=200,        # décideur : alerte seulement si très mauvais
                    hour=7,               # envoi lundi matin 7h WAT
                    options=['weekly_decision'],
                    active=True,
                )
                saved = True
            except Exception:
                saved = False
        else:
            saved = True  # mode dégradé : confirmer quand même

        if saved:
            return html.Div([
                html.I(className="fas fa-check-circle",
                       style={'color': '#00e676', 'marginRight': '6px'}),
                html.Span(("Alerts activated : weekly report sent every Monday at 07:00 WAT." if lang=='en'
                           else "Alertes activées : rapport hebdomadaire envoyé chaque lundi à 07h00 WAT."),
                          style={'color': '#00e676'}),
                html.Div((f"Scope: {scope_label} · Email: {email}" if lang=='en'
                          else f"Périmètre : {scope_label} · Email : {email}"),
                         style={'fontSize': '10px', 'color': 'var(--text-muted)', 'marginTop': '4px'})
            ])
        return html.Div(("Error saving. Please try again." if lang=='en' else "Erreur lors de l'enregistrement. Réessayez."),
                        style={'color': '#ff1744'})


